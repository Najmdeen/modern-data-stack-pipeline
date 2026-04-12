"""
AWS Retail Analytics Pipeline DAG

Data flow:
  S3 (raw CSVs) → RDS Postgres (Bronze) → Silver → Gold → dbt Models

Schedule: Daily
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.providers.amazon.aws.sensors.s3 import S3KeySensor
import os

# Default arguments for the DAG operations
default_args = {
    'owner': 'data_engineer',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

# S3 config from environment (set in docker-compose.yml)
S3_BUCKET = os.getenv('S3_BUCKET_NAME', 'your-s3-bucket-name')
S3_PREFIX = os.getenv('S3_RAW_PREFIX', 'raw/retail/')

# Define the DAG
with DAG(
    dag_id='retail_analytics_pipeline',
    default_args=default_args,
    description='AWS Retail Data Pipeline (S3 -> RDS Bronze -> Silver -> Gold)',
    schedule_interval='@daily',
    start_date=datetime(2026, 4, 1),
    catchup=False,
    tags=['retail', 'analytics', 'aws', 's3', 'rds'],
) as dag:

    # Task 0: Check that raw data exists in S3 before starting
    check_s3_data = S3KeySensor(
        task_id='check_s3_raw_data',
        bucket_name=S3_BUCKET,
        bucket_key=f'{S3_PREFIX}sales_data.csv',
        aws_conn_id='aws_default',
        poke_interval=60,
        timeout=300,
        mode='poke',
    )

    # Task 1: Stream CSVs from S3 into RDS Postgres (Bronze Layer)
    ingest_bronze_task = BashOperator(
        task_id='ingest_bronze',
        bash_command='python /opt/airflow/scripts/ingest_to_postgres.py',
    )

    # Task 2: Transform Bronze to Silver Tables
    transform_silver_task = BashOperator(
        task_id='transform_silver',
        bash_command='python /opt/airflow/scripts/transform_silver.py',
    )

    # Task 3: Transform Silver to Gold Tables (Marts)
    transform_gold_task = BashOperator(
        task_id='transform_gold',
        bash_command='python /opt/airflow/scripts/transform_gold.py',
    )

    # Task 4: Run dbt models for validation and documentation
    dbt_run_task = BashOperator(
        task_id='dbt_run',
        bash_command='cd /opt/airflow/retail_analytics && dbt run --profiles-dir .',
    )

    # Set up task dependencies
    # S3 check → Ingest from S3 → Silver transforms → Gold marts → dbt validation
    check_s3_data >> ingest_bronze_task >> transform_silver_task >> transform_gold_task >> dbt_run_task
