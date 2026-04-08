/*
    Silver Sales — Cleaned & typed daily sales transactions

    Transformations:
    1. Cast text columns to proper types (DATE, NUMERIC)
    2. Default null sales/revenue/stock to 0
    3. Drop rows with null price (unusable for analysis)
    4. Standardize empty strings to NULL
    5. Trim whitespace from IDs
*/

WITH raw AS (
    SELECT * FROM {{ source('bronze', 'bronze_sales') }}
),

cleaned AS (
    SELECT
        -- Keys
        TRIM(product_id)    AS product_id,
        TRIM(store_id)      AS store_id,

        -- Date
        CAST(TRIM(date) AS DATE) AS sale_date,

        -- Numeric measures (default nulls/blanks to 0)
        COALESCE(NULLIF(TRIM(sales), ''), '0')::NUMERIC(12,2)     AS units_sold,
        COALESCE(NULLIF(TRIM(revenue), ''), '0')::NUMERIC(12,2)   AS revenue,
        COALESCE(NULLIF(TRIM(stock), ''), '0')::NUMERIC(12,2)     AS stock_level,
        NULLIF(TRIM(price), '')::NUMERIC(12,2)                      AS unit_price,

        -- Promotions (standardize empty strings to NULL)
        NULLIF(TRIM(promo_type_1), '')          AS promo_type_1,
        NULLIF(TRIM(promo_bin_1), '')           AS promo_bin_1,
        NULLIF(TRIM(promo_type_2), '')          AS promo_type_2,
        NULLIF(TRIM(promo_bin_2), '')           AS promo_bin_2,
        NULLIF(TRIM(promo_discount_2), '')      AS promo_discount_2,
        NULLIF(TRIM(promo_discount_type_2), '') AS promo_discount_type_2,

        -- Derived flags
        CASE
            WHEN NULLIF(TRIM(promo_bin_1), '') IS NOT NULL THEN TRUE
            ELSE FALSE
        END AS has_promo_1,

        CASE
            WHEN NULLIF(TRIM(promo_bin_2), '') IS NOT NULL THEN TRUE
            ELSE FALSE
        END AS has_promo_2

    FROM raw
    WHERE
        -- Drop rows with no price (3% of data — unusable)
        NULLIF(TRIM(price), '') IS NOT NULL
)

SELECT * FROM cleaned
