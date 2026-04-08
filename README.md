# Modern Data Stack - Retail Sales Pipeline

This repository contains an end-to-end data engineering pipeline built to ingest, transform, and orchestrate ~20 million rows of retail sales data originally sourced from Kaggle.

## Architecture & Tech Stack

This project utilizes a modern data stack running entirely on Docker containers in a local environment:

- **Ingestion & Processing:** Python, Pandas, SQLAlchemy, `psycopg2` (using `COPY` for bulk ingest speeds)
- **Database / Data Warehouse:** PostgreSQL 13
- **Data Transformation:** SQL, `dbt` conventions (deployed via Python directly)
- **Orchestration:** Apache Airflow 2.7.0
- **Containerization:** Docker & Docker Compose

## Pipeline Workflow

The pipeline consists of three automated steps orchestrated by the `retail_analytics_pipeline` DAG in Airflow:

1. **Bronze Layer (Ingest):** 
   - Downloads a 1GB dataset of daily retail transactions, product catalogs, and store info.
   - Bulk loads raw CSVs into Postgres with `if_exists="replace"` using `psycopg2` COPY for high-performance memory management.
   - *Tables:* `bronze_sales`, `bronze_products`, `bronze_stores`

2. **Silver Layer (Clean):** 
   - Handles type casting, fills in missing values (e.g. defaulting null promotions or missing `cluster_id`s), trims trailing whitespace, and formats timestamps.
   - *Tables:* `silver_sales`, `silver_products`, `silver_stores`

3. **Gold Layer (Marts):**
   - Applies complex business logic to compute key metrics suitable for Dashboarding.
   - *Tables:*
     - `gold_daily_sales_summary`: Denormalized fact table joining products, stores, and sales at a daily grain (~18M rows).
     - `gold_product_performance`: Product-level KPIs measuring revenue, sales frequency, and promotional impact.
     - `gold_store_performance`: Store-level spatial analytics computing revenue efficiency (sales per store size).

## Getting Started

### 1. Prerequisites
- Docker and Docker Compose installed.
- Kaggle API token stored locally (setup environment variable `KAGGLE_API_TOKEN` if running the pull script manually).

### 2. Spinning Up the Infrastructure
Start the data warehouse and Airflow scheduler:
```bash
docker compose up -d
```

### 3. Orchestrating the DAG
Airflow automatically imports the DAG from `airflow/dags/pipeline_dag.py`.
Navigate to Airflow to monitor data loads:
- **URL:** `http://localhost:8080`
- **Username:** `admin`
- **Password:** `CXzRp8f8VPuwY5ww`

Once triggered, Airflow will run the ingest sequence passing data from Bronze ➡️ Silver ➡️ Gold inside the secure PostgreSQL database (`analytics`).

## File Structure

```text
modern-data-stack-pipeline/
│
├── airflow/
│   └── dags/
│       └── pipeline_dag.py             <- Orchestrates the 3 steps
│
├── data/                               <- Raw datasets flattened locally by Python
│
├── retail_analytics/                   <- dbt config (source metadata, schema tests)
│   ├── models/
│   │   ├── staging/
│   │   ├── silver/
│   │   └── marts/
│   └── dbt_project.yml
│
├── scripts/
│   ├── pull_kaggle_data.py             <- Connects to CLI via Kaggle API
│   ├── ingest_to_postgres.py           <- Bronze layer ingest
│   ├── transform_silver.py             <- Silver layer SQL transforms
│   └── transform_gold.py               <- Gold layer SQL transforms
│
├── .env                                <- Security credentials
├── .gitignore                          <- Version control config 
├── docker-compose.yml                  <- Service definitions
├── requirements.txt                    <- PIP dependencies
└── README.md                           <- You are here!
```
