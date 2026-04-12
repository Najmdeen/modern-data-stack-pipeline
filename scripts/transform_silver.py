"""
Silver Layer Transformations — S3 → RDS Postgres

Applies the same cleaning logic as the dbt models against RDS Postgres:
  - bronze_sales    → silver_sales
  - bronze_products → silver_products
  - bronze_stores   → silver_stores

Reads RDS credentials from .env file.

Usage:
    python scripts/transform_silver.py
"""

import os
import sys
import time
from pathlib import Path

import pandas as pd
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
# Transformations
# ---------------------------------------------------------------------------

def transform_sales(engine):
    """Clean bronze_sales → silver_sales."""
    print("\n⚙ Transforming silver_sales...")
    start = time.time()

    # Use SQL to do the heavy lifting in-database (19M rows too large for pandas)
    sql = """
    DROP TABLE IF EXISTS silver_sales;
    CREATE TABLE silver_sales AS
    SELECT
        TRIM(product_id)    AS product_id,
        TRIM(store_id)      AS store_id,
        CAST(TRIM(date) AS DATE) AS sale_date,

        COALESCE(NULLIF(TRIM(sales), ''), '0')::NUMERIC(12,2)     AS units_sold,
        COALESCE(NULLIF(TRIM(revenue), ''), '0')::NUMERIC(12,2)   AS revenue,
        COALESCE(NULLIF(TRIM(stock), ''), '0')::NUMERIC(12,2)     AS stock_level,
        NULLIF(TRIM(price), '')::NUMERIC(12,2)                      AS unit_price,

        NULLIF(TRIM(promo_type_1), '')          AS promo_type_1,
        NULLIF(TRIM(promo_bin_1), '')           AS promo_bin_1,
        NULLIF(TRIM(promo_type_2), '')          AS promo_type_2,
        NULLIF(TRIM(promo_bin_2), '')           AS promo_bin_2,
        NULLIF(TRIM(promo_discount_2), '')      AS promo_discount_2,
        NULLIF(TRIM(promo_discount_type_2), '') AS promo_discount_type_2,

        CASE WHEN NULLIF(TRIM(promo_bin_1), '') IS NOT NULL THEN TRUE ELSE FALSE END AS has_promo_1,
        CASE WHEN NULLIF(TRIM(promo_bin_2), '') IS NOT NULL THEN TRUE ELSE FALSE END AS has_promo_2

    FROM bronze_sales
    WHERE NULLIF(TRIM(price), '') IS NOT NULL;
    """

    with engine.begin() as conn:
        conn.execute(text(sql))
        result = conn.execute(text("SELECT COUNT(*) FROM silver_sales"))
        count = result.scalar()

    elapsed = time.time() - start
    print(f"  ✔ silver_sales: {count:,} rows ({elapsed:.1f}s)")
    return count


def transform_products(engine):
    """Clean bronze_products → silver_products."""
    print("\n⚙ Transforming silver_products...")
    start = time.time()

    sql = """
    DROP TABLE IF EXISTS silver_products;
    CREATE TABLE silver_products AS
    SELECT
        TRIM(product_id) AS product_id,
        product_length,
        product_depth,
        product_width,
        COALESCE(NULLIF(TRIM(cluster_id), ''), 'unknown') AS cluster_id,
        TRIM(hierarchy1_id) AS department_id,
        TRIM(hierarchy2_id) AS category_id,
        TRIM(hierarchy3_id) AS subcategory_id,
        TRIM(hierarchy4_id) AS segment_id,
        TRIM(hierarchy5_id) AS sku_group_id,
        ROUND((product_length * product_depth * product_width)::NUMERIC, 1) AS product_volume
    FROM bronze_products;
    """

    with engine.begin() as conn:
        conn.execute(text(sql))
        result = conn.execute(text("SELECT COUNT(*) FROM silver_products"))
        count = result.scalar()

    elapsed = time.time() - start
    print(f"  ✔ silver_products: {count:,} rows ({elapsed:.1f}s)")
    return count


def transform_stores(engine):
    """Clean bronze_stores → silver_stores."""
    print("\n⚙ Transforming silver_stores...")
    start = time.time()

    sql = """
    DROP TABLE IF EXISTS silver_stores;
    CREATE TABLE silver_stores AS
    SELECT
        TRIM(store_id)     AS store_id,
        TRIM(storetype_id) AS store_type,
        store_size,
        TRIM(city_id)      AS city_id,
        CASE
            WHEN store_size <= 20 THEN 'small'
            WHEN store_size <= 40 THEN 'medium'
            WHEN store_size <= 60 THEN 'large'
            ELSE 'flagship'
        END AS store_size_category
    FROM bronze_stores;
    """

    with engine.begin() as conn:
        conn.execute(text(sql))
        result = conn.execute(text("SELECT COUNT(*) FROM silver_stores"))
        count = result.scalar()

    elapsed = time.time() - start
    print(f"  ✔ silver_stores: {count:,} rows ({elapsed:.1f}s)")
    return count


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 55)
    print("  Silver Layer Transformations")
    print("=" * 55)

    engine = get_engine()
    overall_start = time.time()

    transform_sales(engine)
    transform_products(engine)
    transform_stores(engine)

    total = time.time() - overall_start

    print(f"\n{'='*55}")
    print(f"  ✅ All silver tables created in {total:.1f}s")
    print(f"{'='*55}")

    # Final summary
    with engine.connect() as conn:
        for table in ["silver_sales", "silver_products", "silver_stores"]:
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
            count = result.scalar()
            print(f"    {table:<25} {count:>12,} rows")
    print()
