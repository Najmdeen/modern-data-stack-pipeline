# 📁 AWS Project Repository Structure

```text
modern-data-stack-pipeline/
├── .env                     # AWS and RDS credentials
├── .gitignore               # Ignores sensitive data and local environments
├── docker-compose.yml       # Airflow orchestration (configured for remote RDS)
├── requirements.txt         # Python dependencies (includes boto3, s3fs)
├── README.md                # Project documentation and portfolio showcase
├── AWS_DEPLOYMENT.md        # Step-by-step EC2/RDS deployment guide
├── repo_structure.md        # This file
│
├── airflow/
│   └── dags/
│       └── pipeline_dag.py  # Airflow DAG (S3 Sensor -> Bronze -> Silver -> Gold -> dbt)
│
├── data/                    # Directory for temporary Kaggle downloads (Empty/Gitignored)
│
├── retail_analytics/        # dbt project directory
│   ├── profiles.yml         # dbt RDS connection configuration
│   ├── dbt_project.yml      # dbt project configurations
│   └── models/
│       ├── staging/         # Bronze layer source references
│       ├── silver/          # Cleaning tests and schemas
│       └── marts/           # Gold layer tests and schemas
│
└── scripts/
    ├── ec2_setup.sh         # EC2 Amazon Linux bootstrap script
    ├── pull_kaggle_data.py  # Download datasets from Kaggle API
    ├── upload_to_s3.py      # Push raw CSV data to Amazon S3
    ├── ingest_to_postgres.py# Stream data from S3 directly to Amazon RDS (Bronze)
    ├── transform_silver.py  # Execute silver transformations on RDS
    └── transform_gold.py    # Execute gold aggregations on RDS
```
