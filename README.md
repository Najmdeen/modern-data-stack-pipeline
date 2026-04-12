# 🛒 Modern Retail Data Stack on AWS

![Python](https://img.shields.io/badge/Python-3.11-blue) ![AWS](https://img.shields.io/badge/AWS-S3%20%7C%20RDS%20%7C%20EC2-FF9900) ![Airflow](https://img.shields.io/badge/Apache_Airflow-2.7-017CEE) ![dbt](https://img.shields.io/badge/dbt-Data_Build_Tool-FF694B) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-13-336791) ![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)

An end-to-end, Medallion Architecture (Bronze, Silver, Gold) data pipeline designed to process 19+ million rows of retail sales data. This project orchestrates the ingestion, transformation, and modeling of data using industry-standard tools deployed entirely on AWS infrastructure.

---

## 🏗️ System Architecture

### ☁️ Cloud Production Architecture (AWS)
The primary deployment of this pipeline leverages AWS for scalable storage, compute, and warehousing.

```mermaid
flowchart LR
    subgraph External ["External"]
        K[Kaggle Dataset]
    end
    
    subgraph AWS ["AWS Cloud Architecture"]
        S3[Amazon S3<br/>Raw Data Lake]
        EC2[Amazon EC2<br/>Apache Airflow Orchestration]
        RDS[(Amazon RDS<br/>PostgreSQL Data Warehouse)]
        DBT{{dbt<br/>Data Transformations}}
    end

    K -- pull_kaggle_data.py --> S3
    EC2 -- 1. Triggers S3 Sensor --> S3
    EC2 -- 2. Triggers Ingest --> S3
    S3 -- Streams in memory --> RDS
    EC2 -- 3. Orchestrates --> DBT
    DBT -- Executes Medallion SQL --> RDS

    style S3 fill:#FF9900,stroke:#232F3E,stroke-width:2px,color:white
    style EC2 fill:#FF9900,stroke:#232F3E,stroke-width:2px,color:white
    style RDS fill:#336791,stroke:#232F3E,stroke-width:2px,color:white
    style DBT fill:#FF694B,stroke:#232F3E,stroke-width:2px,color:white
```

1. **Storage (Amazon S3):** Acts as our Data Lake, holding ~1GB of raw Kaggle CSV extracts.
2. **Orchestration (Amazon EC2):** Hosts Apache Airflow inside Docker containers to schedule and execute the pipeline.
3. **Data Warehouse (Amazon RDS - PostgreSQL):** Serves as the central repository where data is streamed, stored, and transformed.

### 💻 Local Development Architecture
For local testing, the pipeline can be spun up completely offline using Docker Compose.

```mermaid
flowchart LR
    subgraph External ["External"]
        K[Kaggle Dataset]
    end
    
    subgraph LocalEnv ["Local Environment (Dockerized)"]
        DIR[Local Disk<br/>/data Directory]
        AIRFLOW[Docker Container<br/>Apache Airflow]
        PG[(Docker Container<br/>PostgreSQL 13)]
        DBT{{dbt<br/>Data Transformations}}
    end

    K -- pull_kaggle_data.py --> DIR
    AIRFLOW -- 1. Triggers Ingest --> DIR
    DIR -- Bulk COPY --> PG
    AIRFLOW -- 2. Orchestrates --> DBT
    DBT -- Executes Medallion SQL --> PG

    style DIR fill:#2496ED,stroke:#fff,stroke-width:2px,color:white
    style AIRFLOW fill:#017CEE,stroke:#fff,stroke-width:2px,color:white
    style PG fill:#336791,stroke:#fff,stroke-width:2px,color:white
    style DBT fill:#FF694B,stroke:#fff,stroke-width:2px,color:white
```

---

## ⚙️ Pipeline Orchestration (Apache Airflow)

The entire ETL process is managed by Apache Airflow. The DAG `retail_analytics_pipeline` ensures tasks run in the correct dependency order, starting only when raw data is confirmed in S3.

> **[PLACEHOLDER: Insert Airflow Graph View Screenshot here]**
> *(Image path: `![Airflow Graph](images/airflow-graph.png)`)*
*Caption: Airflow DAG successfully executing the S3 Sensor, Bronze Ingestion, Silver/Gold Transforms, and dbt models.*

> **[PLACEHOLDER: Insert Airflow Grid/Tree View Screenshot here]**
> *(Image path: `![Airflow Grid](images/airflow-grid.png)`)*
*Caption: Historical view of successful daily pipeline runs.*

---

## 📈 Data Modeling & Lineage (dbt)

Data transformations follow the **Medallion Architecture**, progressing from raw tables to business-ready marts. We use **dbt (data build tool)** to define these transformations, run data quality tests (uniqueness, not-null), and generate documentation.

> **[PLACEHOLDER: Insert dbt Lineage Graph Screenshot here]**
> *(Image path: `![dbt Lineage](images/dbt-lineage.png)`)*
*Caption: Auto-generated dbt DAG showing the flow from Bronze sources to Silver cleaned tables, ending in Gold aggregated marts.*

### The Medallion Layers:
*   🥉 **Bronze:** Raw data streamed directly from S3 into Postgres using memory-efficient chunking (`psycopg2 COPY`).
*   🥈 **Silver:** Cleaned data (type casting, whitespace trimming, handling nulls/missing prices).
*   🥇 **Gold:** Business-level aggregations (e.g., `gold_store_performance`, `gold_product_performance`) ready for BI tools like Tableau or PowerBI.

---

## ☁️ Cloud Infrastructure Details

This project is fully functional on the cloud. Below is the active AWS infrastructure:

<p align="center">
  <b>Amazon S3 (Data Lake)</b><br>
  <i>[PLACEHOLDER: Insert screenshot of S3 bucket showing the 1GB sales_data.csv file]</i><br>
  <code>![S3 Bucket](images/s3-bucket.png)</code>
</p>

<p align="center">
  <b>Amazon RDS (Data Warehouse)</b><br>
  <i>[PLACEHOLDER: Insert screenshot of the RDS Database dashboard showing "Available" status]</i><br>
  <code>![RDS Dashboard](images/rds-dashboard.png)</code>
</p>

---

## 📊 Final Output (Business Value)

The final product of this pipeline is clean, queryable data that answers critical business questions about product volume, promotional impact, and store efficiency.

> **[PLACEHOLDER: Insert screenshot of a SQL query result in DBeaver/pgAdmin showing the gold_store_performance table]**
> *(Image path: `![Data Output](images/sql-output.png)`)*

---

## 🚀 How to Run This Project

1. **Local Setup:** See the default `README.md` for running locally via Docker.
2. **AWS Deployment:** Follow the step-by-step instructions in the [AWS Deployment Guide](AWS_DEPLOYMENT.md) to launch the EC2 instance, provision RDS, and trigger the cloud pipeline.
