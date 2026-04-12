"""
Gold Layer Transformations — Mart Tables (RDS Postgres)

Creates 3 gold-layer analytics tables from the silver layer in RDS:
  - silver_sales + silver_products + silver_stores → gold_daily_sales_summary
  - silver_sales + silver_products                → gold_product_performance
  - silver_sales + silver_stores                  → gold_store_performance

Reads RDS credentials from .env file.

Usage:
    python scripts/transform_gold.py
"""

import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def get_engine():
    """Build SQLAlchemy engine from environment variables (points to RDS)."""
    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD")
    host = os.getenv("POSTGRES_HOST")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB")

    if not all([user, password, host, db]):
        print("ERROR: Missing POSTGRES credentials in .env")
        print("Required: POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_HOST, POSTGRES_DB")
        sys.exit(1)

    url = f"postgresql://{user}:{password}@{host}:{port}/{db}"
    engine = create_engine(url)

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print(f"✔ Connected to RDS Postgres ({host}:{port}/{db})")
    except Exception as e:
        print(f"ERROR: Could not connect to RDS Postgres: {e}")
        sys.exit(1)

    return engine


# ---------------------------------------------------------------------------
# Gold Table SQL
# ---------------------------------------------------------------------------

GOLD_DAILY_SALES = """
DROP TABLE IF EXISTS gold_daily_sales_summary;
CREATE TABLE gold_daily_sales_summary AS
WITH daily_agg AS (
    SELECT
        s.product_id, s.store_id, s.sale_date,
        SUM(s.units_sold)        AS total_units_sold,
        SUM(s.revenue)           AS total_revenue,
        AVG(s.unit_price)        AS avg_unit_price,
        AVG(s.stock_level)       AS avg_stock_level,
        MAX(s.has_promo_1::INT)  AS had_promo_1,
        MAX(s.has_promo_2::INT)  AS had_promo_2
    FROM silver_sales s
    GROUP BY s.product_id, s.store_id, s.sale_date
)
SELECT
    d.sale_date, d.product_id, d.store_id,
    p.department_id, p.category_id, p.subcategory_id, p.cluster_id,
    st.store_type, st.store_size, st.store_size_category, st.city_id,
    d.total_units_sold, d.total_revenue, d.avg_unit_price, d.avg_stock_level,
    d.had_promo_1, d.had_promo_2,
    EXTRACT(YEAR FROM d.sale_date)  AS sale_year,
    EXTRACT(MONTH FROM d.sale_date) AS sale_month,
    EXTRACT(DOW FROM d.sale_date)   AS day_of_week,
    CASE WHEN d.total_units_sold > 0 THEN TRUE ELSE FALSE END AS had_sales
FROM daily_agg d
LEFT JOIN silver_products p ON d.product_id = p.product_id
LEFT JOIN silver_stores st  ON d.store_id   = st.store_id;
"""

GOLD_PRODUCT_PERFORMANCE = """
DROP TABLE IF EXISTS gold_product_performance;
CREATE TABLE gold_product_performance AS
SELECT
    s.product_id, p.department_id, p.category_id,
    p.subcategory_id, p.cluster_id, p.product_volume,
    COUNT(*)                                     AS total_records,
    SUM(s.units_sold)                            AS total_units_sold,
    SUM(s.revenue)                               AS total_revenue,
    ROUND(AVG(s.revenue), 2)                     AS avg_daily_revenue,
    ROUND(AVG(s.unit_price), 2)                  AS avg_unit_price,
    SUM(CASE WHEN s.units_sold > 0 THEN 1 ELSE 0 END) AS days_with_sales,
    SUM(CASE WHEN s.units_sold = 0 THEN 1 ELSE 0 END) AS days_without_sales,
    ROUND(SUM(CASE WHEN s.units_sold > 0 THEN 1 ELSE 0 END)::NUMERIC / NULLIF(COUNT(*), 0) * 100, 1) AS sales_rate_pct,
    ROUND(AVG(s.stock_level), 1)                 AS avg_stock_level,
    SUM(CASE WHEN s.has_promo_1 THEN s.revenue ELSE 0 END)     AS promo1_revenue,
    SUM(CASE WHEN NOT s.has_promo_1 THEN s.revenue ELSE 0 END) AS non_promo_revenue,
    SUM(CASE WHEN s.has_promo_1 THEN 1 ELSE 0 END)             AS promo1_days,
    MIN(s.sale_date) AS first_sale_date,
    MAX(s.sale_date) AS last_sale_date
FROM silver_sales s
LEFT JOIN silver_products p ON s.product_id = p.product_id
GROUP BY s.product_id, p.department_id, p.category_id,
         p.subcategory_id, p.cluster_id, p.product_volume;
"""

GOLD_STORE_PERFORMANCE = """
DROP TABLE IF EXISTS gold_store_performance;
CREATE TABLE gold_store_performance AS
SELECT
    s.store_id, st.store_type, st.store_size,
    st.store_size_category, st.city_id,
    COUNT(*)                                     AS total_records,
    COUNT(DISTINCT s.product_id)                 AS unique_products_sold,
    SUM(s.units_sold)                            AS total_units_sold,
    SUM(s.revenue)                               AS total_revenue,
    ROUND(AVG(s.revenue), 2)                     AS avg_daily_revenue,
    ROUND(SUM(s.revenue) / NULLIF(st.store_size, 0), 2) AS revenue_per_size_unit,
    SUM(CASE WHEN s.units_sold > 0 THEN 1 ELSE 0 END) AS transactions_with_sales,
    ROUND(SUM(CASE WHEN s.units_sold > 0 THEN 1 ELSE 0 END)::NUMERIC / NULLIF(COUNT(*), 0) * 100, 1) AS sales_rate_pct,
    SUM(CASE WHEN s.has_promo_1 THEN s.revenue ELSE 0 END)     AS promo1_revenue,
    SUM(CASE WHEN NOT s.has_promo_1 THEN s.revenue ELSE 0 END) AS non_promo_revenue,
    ROUND(AVG(s.stock_level), 1)                 AS avg_stock_level,
    MIN(s.sale_date) AS first_sale_date,
    MAX(s.sale_date) AS last_sale_date
FROM silver_sales s
LEFT JOIN silver_stores st ON s.store_id = st.store_id
GROUP BY s.store_id, st.store_type, st.store_size,
         st.store_size_category, st.city_id;
"""

GOLD_TABLES = {
    "gold_daily_sales_summary": GOLD_DAILY_SALES,
    "gold_product_performance": GOLD_PRODUCT_PERFORMANCE,
    "gold_store_performance":   GOLD_STORE_PERFORMANCE,
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 55)
    print("  Gold Layer Transformations — Mart Tables")
    print("=" * 55)

    engine = get_engine()
    overall_start = time.time()

    for table_name, sql in GOLD_TABLES.items():
        print(f"\n⚙ Building {table_name}...")
        start = time.time()

        with engine.begin() as conn:
            conn.execute(text(sql))
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            count = result.scalar()

        elapsed = time.time() - start
        print(f"  ✔ {table_name}: {count:,} rows ({elapsed:.1f}s)")

    total = time.time() - overall_start
    print(f"\n{'='*55}")
    print(f"  ✅ All gold tables created in {total:.1f}s")
    print(f"{'='*55}")

    with engine.connect() as conn:
        for table_name in GOLD_TABLES:
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            count = result.scalar()
            print(f"    {table_name:<35} {count:>10,} rows")
    print()
