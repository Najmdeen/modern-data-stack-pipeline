/*
    Silver Products — Cleaned product catalog with readable hierarchy

    Transformations:
    1. Fill missing cluster_id with 'unknown'
    2. Rename hierarchy columns for readability
    3. Ensure proper types on dimensions
*/

WITH raw AS (
    SELECT * FROM {{ source('bronze', 'bronze_products') }}
),

cleaned AS (
    SELECT
        TRIM(product_id)    AS product_id,

        -- Physical dimensions
        product_length,
        product_depth,
        product_width,

        -- Cluster (fill missing with 'unknown')
        COALESCE(NULLIF(TRIM(cluster_id), ''), 'unknown') AS cluster_id,

        -- Category hierarchy (renamed for readability)
        TRIM(hierarchy1_id) AS department_id,
        TRIM(hierarchy2_id) AS category_id,
        TRIM(hierarchy3_id) AS subcategory_id,
        TRIM(hierarchy4_id) AS segment_id,
        TRIM(hierarchy5_id) AS sku_group_id,

        -- Derived: product volume (L x D x W)
        ROUND((product_length * product_depth * product_width)::NUMERIC, 1) AS product_volume

    FROM raw
)

SELECT * FROM cleaned
