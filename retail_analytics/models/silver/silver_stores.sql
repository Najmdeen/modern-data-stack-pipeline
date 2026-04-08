/*
    Silver Stores — Cleaned store data with size categories

    Transformations:
    1. Add store_size_category (small / medium / large / flagship)
    2. Ensure clean IDs
*/

WITH raw AS (
    SELECT * FROM {{ source('bronze', 'bronze_stores') }}
),

cleaned AS (
    SELECT
        TRIM(store_id)       AS store_id,
        TRIM(storetype_id)   AS store_type,
        store_size,
        TRIM(city_id)        AS city_id,

        -- Derived: size category based on store_size distribution
        CASE
            WHEN store_size <= 20 THEN 'small'
            WHEN store_size <= 40 THEN 'medium'
            WHEN store_size <= 60 THEN 'large'
            ELSE 'flagship'
        END AS store_size_category

    FROM raw
)

SELECT * FROM cleaned
