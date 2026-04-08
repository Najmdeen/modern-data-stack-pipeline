/*
    Gold Daily Sales Summary

    Denormalized fact table joining silver_sales + silver_products + silver_stores.
    Aggregated to daily grain per product-store combination.
    This is the primary table dashboards and analysts should query.
*/

WITH daily_agg AS (
    SELECT
        s.product_id,
        s.store_id,
        s.sale_date,
        SUM(s.units_sold)       AS total_units_sold,
        SUM(s.revenue)          AS total_revenue,
        AVG(s.unit_price)       AS avg_unit_price,
        AVG(s.stock_level)      AS avg_stock_level,
        MAX(s.has_promo_1::INT) AS had_promo_1,
        MAX(s.has_promo_2::INT) AS had_promo_2
    FROM silver_sales s
    GROUP BY s.product_id, s.store_id, s.sale_date
)

SELECT
    d.sale_date,
    d.product_id,
    d.store_id,

    -- Product dimensions
    p.department_id,
    p.category_id,
    p.subcategory_id,
    p.cluster_id,

    -- Store dimensions
    st.store_type,
    st.store_size,
    st.store_size_category,
    st.city_id,

    -- Measures
    d.total_units_sold,
    d.total_revenue,
    d.avg_unit_price,
    d.avg_stock_level,
    d.had_promo_1,
    d.had_promo_2,

    -- Derived
    EXTRACT(YEAR FROM d.sale_date)  AS sale_year,
    EXTRACT(MONTH FROM d.sale_date) AS sale_month,
    EXTRACT(DOW FROM d.sale_date)   AS day_of_week,
    CASE WHEN d.total_units_sold > 0 THEN TRUE ELSE FALSE END AS had_sales

FROM daily_agg d
LEFT JOIN silver_products p ON d.product_id = p.product_id
LEFT JOIN silver_stores st  ON d.store_id   = st.store_id
