modern-data-stack-pipeline/
│
├── airflow/
│   └── dags/
│       └── pipeline_dag.py
│
├── retail_analytics/                     <- Renamed from dbt/analytics_project
│   ├── dbt_project.yml
│   └── models/
│       ├── staging/
│       │   └── sources.yml               <- Defines our bronze source tables
│       ├── silver/                       <- Added Silver Data Layer
│       │   ├── schema.yml
│       │   ├── silver_products.sql
│       │   ├── silver_sales.sql
│       │   └── silver_stores.sql
│       └── marts/                        <- Expanded Gold Layer to 3 Marts
│           ├── schema.yml
│           ├── gold_daily_sales_summary.sql
│           ├── gold_product_performance.sql
│           └── gold_store_performance.sql
│
├── scripts/
│   ├── pull_kaggle_data.py               <- Added Kaggle download automation
│   ├── ingest_to_postgres.py             <- Renamed from ingest.py (Bronze layer)
│   ├── transform_silver.py               <- Python fallback for Silver layer
│   └── transform_gold.py                 <- Python fallback for Gold layer
│
├── data/                                 <- Flattened raw CSVs
│   ├── sales_data.csv
│   ├── product_hierarchy.csv
│   └── store_cities.csv
│
├── .env                                  <- Added environment variables (Git ignored)
├── .gitignore                            <- Added gitignore
├── docker-compose.yml                    <- Updated with volumes & dependencies
├── requirements.txt
└── README.md
