/*
    Gold Product Performance

    Product-level KPIs across the full date range:
    - Total revenue & units
    - Avg price, promo impact
    - Sales days vs zero-sales days
*/

SELECT
    s.product_id,
    p.department_id,
    p.category_id,
    p.subcategory_id,
    p.cluster_id,
    p.product_volume,

    -- Volume metrics
    COUNT(*)                                    AS total_records,
    SUM(s.units_sold)                           AS total_units_sold,
    SUM(s.revenue)                              AS total_revenue,
    ROUND(AVG(s.revenue), 2)                    AS avg_daily_revenue,
    ROUND(AVG(s.unit_price), 2)                 AS avg_unit_price,

    -- Sales activity
    SUM(CASE WHEN s.units_sold > 0 THEN 1 ELSE 0 END) AS days_with_sales,
    SUM(CASE WHEN s.units_sold = 0 THEN 1 ELSE 0 END) AS days_without_sales,
    ROUND(
        SUM(CASE WHEN s.units_sold > 0 THEN 1 ELSE 0 END)::NUMERIC
        / NULLIF(COUNT(*), 0) * 100, 1
    ) AS sales_rate_pct,

    -- Stock
    ROUND(AVG(s.stock_level), 1)                AS avg_stock_level,

    -- Promo impact
    SUM(CASE WHEN s.has_promo_1 THEN s.revenue ELSE 0 END)     AS promo1_revenue,
    SUM(CASE WHEN NOT s.has_promo_1 THEN s.revenue ELSE 0 END) AS non_promo_revenue,
    SUM(CASE WHEN s.has_promo_1 THEN 1 ELSE 0 END)             AS promo1_days,

    -- Date range
    MIN(s.sale_date) AS first_sale_date,
    MAX(s.sale_date) AS last_sale_date

FROM silver_sales s
LEFT JOIN silver_products p ON s.product_id = p.product_id
GROUP BY
    s.product_id, p.department_id, p.category_id,
    p.subcategory_id, p.cluster_id, p.product_volume
