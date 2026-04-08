from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

# Default arguments for the DAG operations
default_args = {
    'owner': 'data_engineer',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

# Define the DAG
with DAG(
    dag_id='retail_analytics_pipeline',
    default_args=default_args,
    description='End-to-End Retail Data Pipeline (Ingest -> Silver -> Gold)',
    schedule_interval='@daily',
    start_date=datetime(2026, 4, 1),
    catchup=False,
    tags=['retail', 'analytics'],
) as dag:

    # Task 1: Ingest CSVs to Bronze Tables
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

    # Set up task dependencies
    ingest_bronze_task >> transform_silver_task >> transform_gold_task
