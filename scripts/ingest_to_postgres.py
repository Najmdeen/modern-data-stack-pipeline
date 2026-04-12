"""
Ingest Retail Sales Data from S3 into RDS Postgres (Bronze Layer)

Streams all 3 CSV files directly from S3 into the RDS analytics database:
  - sales_data.csv        → bronze_sales       (chunked streaming, ~1GB)
  - product_hierarchy.csv → bronze_products     (small file)
  - store_cities.csv      → bronze_stores       (small file)

No local disk is used — data flows: S3 → memory → Postgres COPY.
Reads AWS and DB credentials from .env file.

Usage:
    python scripts/ingest_to_postgres.py
"""

import io
import os
import sys
import time
from pathlib import Path

import boto3
from botocore.exceptions import ClientError
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent

# CSV files → target bronze table names
DATASETS = {
    "sales_data.csv":        {"table": "bronze_sales",    "chunksize": 10_000},
    "product_hierarchy.csv": {"table": "bronze_products", "chunksize": None},
    "store_cities.csv":      {"table": "bronze_stores",   "chunksize": None},
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_env():
    """Load AWS and database credentials from .env file."""
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        print("ERROR: .env file not found at", env_path)
        print("Create it with AWS and POSTGRES credentials (see .env template)")
        sys.exit(1)
    load_dotenv(env_path)
    print("✔ Loaded .env credentials")


def get_engine():
    """Build SQLAlchemy engine from environment variables (points to RDS)."""
    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD")
    host = os.getenv("POSTGRES_HOST")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB")

    if not all([user, password, host, db]):
        print("ERROR: Missing POSTGRES credentials in .env")
        print("Required: POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_HOST, POSTGRES_DB")
        sys.exit(1)

    url = f"postgresql://{user}:{password}@{host}:{port}/{db}"
    engine = create_engine(url)

    # Test connection
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print(f"✔ Connected to RDS Postgres ({host}:{port}/{db})")
    except Exception as e:
        print(f"ERROR: Could not connect to RDS Postgres: {e}")
        sys.exit(1)

    return engine


def get_s3_client():
    """Build and return a boto3 S3 client from environment variables."""
    access_key = os.getenv("AWS_ACCESS_KEY_ID")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
    region = os.getenv("AWS_REGION", "us-east-1")

    if not access_key or not secret_key:
        print("ERROR: AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY must be set in .env")
        sys.exit(1)

    try:
        client = boto3.client(
            "s3",
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
        )
        print(f"✔ Connected to AWS S3 (region: {region})")
        return client
    except Exception as e:
        print(f"ERROR: Failed to create S3 client: {e}")
        sys.exit(1)


def copy_from_df(df, table_name, engine):
    """Use psycopg2 COPY for fast bulk insert (bypasses SQLAlchemy parameter limits)."""
    buffer = io.StringIO()
    df.to_csv(buffer, index=False, header=False)
    buffer.seek(0)

    raw_conn = engine.raw_connection()
    try:
        cursor = raw_conn.cursor()
        columns = ", ".join(df.columns)
        cursor.copy_expert(
            f"COPY {table_name} ({columns}) FROM STDIN WITH CSV",
            buffer,
        )
        raw_conn.commit()
    finally:
        raw_conn.close()


def create_table_from_chunk(chunk, table_name, engine):
    """Create table schema from first chunk using pandas (then truncate)."""
    chunk.head(0).to_sql(table_name, engine, if_exists="replace", index=False)


def ingest_file(s3, bucket, s3_key, table_name, engine, chunksize=None):
    """Stream a CSV from S3 directly into Postgres. No local disk used."""
    print(f"\n{'='*55}")
    print(f"  📄 s3://{bucket}/{s3_key} → {table_name}")
    print(f"{'='*55}")

    start = time.time()

    # Get S3 object metadata for size display
    try:
        head = s3.head_object(Bucket=bucket, Key=s3_key)
        file_size_mb = head["ContentLength"] / (1024 * 1024)
        print(f"  Source size: {file_size_mb:.1f} MB")
    except ClientError as e:
        print(f"  ✘ S3 object not found: s3://{bucket}/{s3_key}")
        print(f"    Error: {e}")
        return 0

    # Stream the S3 object body
    try:
        response = s3.get_object(Bucket=bucket, Key=s3_key)
        body = response["Body"]
    except ClientError as e:
        print(f"  ✘ Failed to read from S3: {e}")
        return 0

    total_rows = 0

    try:
        if chunksize:
            # --- Chunked streaming for large files ---
            # S3 StreamingBody → pd.read_csv (chunked) → COPY → Postgres
            print(f"  Streaming in chunks of {chunksize:,} rows (COPY method)...")

            for i, chunk in enumerate(pd.read_csv(body, chunksize=chunksize, dtype=str)):
                if i == 0:
                    create_table_from_chunk(chunk, table_name, engine)
                copy_from_df(chunk, table_name, engine)
                total_rows += len(chunk)
                elapsed = time.time() - start
                if (i + 1) % 10 == 0 or i == 0:
                    print(f"    Chunk {i+1}: {total_rows:>12,} rows loaded  ({elapsed:.1f}s)")

            elapsed = time.time() - start
            print(f"    Done:     {total_rows:>12,} rows streamed ({elapsed:.1f}s)")

        else:
            # --- Single stream for small files ---
            # S3 StreamingBody → pd.read_csv → to_sql → Postgres
            df = pd.read_csv(body)
            df.to_sql(table_name, engine, if_exists="replace", index=False)
            total_rows = len(df)

    finally:
        body.close()  # Always close the S3 stream

    elapsed = time.time() - start

    # --- Verify row count in DB ---
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
        db_count = result.scalar()

    if db_count == total_rows:
        print(f"  ✔ Verified: {db_count:,} rows in {table_name} ({elapsed:.1f}s)")
    else:
        print(f"  ⚠ Row count mismatch! Streamed: {total_rows:,} vs DB: {db_count:,}")

    return total_rows


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 55)
    print("  Bronze Layer Ingest — S3 → RDS Postgres")
    print("=" * 55)

    load_env()

    # Validate S3 config
    bucket_name = os.getenv("S3_BUCKET_NAME")
    raw_prefix = os.getenv("S3_RAW_PREFIX", "raw/retail/")

    if not bucket_name:
        print("ERROR: S3_BUCKET_NAME must be set in .env")
        sys.exit(1)

    if not raw_prefix.endswith("/"):
        raw_prefix += "/"

    engine = get_engine()
    s3 = get_s3_client()

    overall_start = time.time()

    for filename, config in DATASETS.items():
        s3_key = f"{raw_prefix}{filename}"
        ingest_file(s3, bucket_name, s3_key, config["table"], engine, config["chunksize"])

    total_time = time.time() - overall_start

    # --- Final summary ---
    print(f"\n{'='*55}")
    print(f"  ✅ All tables loaded in {total_time:.1f}s")
    print(f"{'='*55}")

    with engine.connect() as conn:
        for config in DATASETS.values():
            table = config["table"]
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
            count = result.scalar()
            print(f"    {table:<25} {count:>12,} rows")

    print()
