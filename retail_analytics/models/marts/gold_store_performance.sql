/*
    Gold Store Performance

    Store-level KPIs:
    - Revenue & units by store
    - Performance by store size category and city
    - Promo effectiveness per store
*/

SELECT
    s.store_id,
    st.store_type,
    st.store_size,
    st.store_size_category,
    st.city_id,

    -- Volume metrics
    COUNT(*)                                    AS total_records,
    COUNT(DISTINCT s.product_id)                AS unique_products_sold,
    SUM(s.units_sold)                           AS total_units_sold,
    SUM(s.revenue)                              AS total_revenue,
    ROUND(AVG(s.revenue), 2)                    AS avg_daily_revenue,

    -- Revenue per unit of store size (efficiency metric)
    ROUND(SUM(s.revenue) / NULLIF(st.store_size, 0), 2) AS revenue_per_size_unit,

    -- Sales activity
    SUM(CASE WHEN s.units_sold > 0 THEN 1 ELSE 0 END) AS transactions_with_sales,
    ROUND(
        SUM(CASE WHEN s.units_sold > 0 THEN 1 ELSE 0 END)::NUMERIC
        / NULLIF(COUNT(*), 0) * 100, 1
    ) AS sales_rate_pct,

    -- Promo impact
    SUM(CASE WHEN s.has_promo_1 THEN s.revenue ELSE 0 END)     AS promo1_revenue,
    SUM(CASE WHEN NOT s.has_promo_1 THEN s.revenue ELSE 0 END) AS non_promo_revenue,

    -- Avg stock
    ROUND(AVG(s.stock_level), 1) AS avg_stock_level,

    -- Date range
    MIN(s.sale_date) AS first_sale_date,
    MAX(s.sale_date) AS last_sale_date

FROM silver_sales s
LEFT JOIN silver_stores st ON s.store_id = st.store_id
GROUP BY
    s.store_id, st.store_type, st.store_size,
    st.store_size_category, st.city_id
