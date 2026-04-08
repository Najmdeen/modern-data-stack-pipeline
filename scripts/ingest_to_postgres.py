"""
Ingest Retail Sales Data into Postgres (Bronze Layer)

Loads all 3 CSV files from data/ into the analytics database:
  - sales_data.csv       → bronze_sales       (chunked, ~1GB)
  - product_hierarchy.csv → bronze_products    (small file)
  - store_cities.csv      → bronze_stores      (small file)

Reads DB credentials from .env file.

Usage:
    python scripts/ingest_to_postgres.py
"""

import io
import os
import sys
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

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
    """Load database credentials from .env file."""
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        print("ERROR: .env file not found at", env_path)
        print("Create it with POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB, POSTGRES_HOST, POSTGRES_PORT")
        sys.exit(1)
    load_dotenv(env_path)
    print("✔ Loaded .env credentials")


def get_engine():
    """Build SQLAlchemy engine from environment variables."""
    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB")

    url = f"postgresql://{user}:{password}@{host}:{port}/{db}"
    engine = create_engine(url)

    # Test connection
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print(f"✔ Connected to Postgres ({host}:{port}/{db})")
    except Exception as e:
        print(f"ERROR: Could not connect to Postgres: {e}")
        sys.exit(1)

    return engine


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


def ingest_file(filepath, table_name, engine, chunksize=None):
    """Load a CSV into Postgres. Uses COPY-based bulk loading for large files."""
    if not filepath.exists():
        print(f"  ⚠ File not found: {filepath.name} — skipping")
        return

    file_size_mb = filepath.stat().st_size / (1024 * 1024)
    print(f"\n{'='*55}")
    print(f"  📄 {filepath.name} ({file_size_mb:.1f} MB) → {table_name}")
    print(f"{'='*55}")

    start = time.time()

    if chunksize:
        # --- Chunked COPY loading for large files ---
        print(f"  Loading in chunks of {chunksize:,} rows (COPY method)...")
        total_rows = 0

        for i, chunk in enumerate(pd.read_csv(filepath, chunksize=chunksize, dtype=str)):
            if i == 0:
                create_table_from_chunk(chunk, table_name, engine)
            copy_from_df(chunk, table_name, engine)
            total_rows += len(chunk)
            elapsed = time.time() - start
            if (i + 1) % 10 == 0 or i == 0:
                print(f"    Chunk {i+1}: {total_rows:>12,} rows loaded  ({elapsed:.1f}s)")

        elapsed = time.time() - start
        print(f"    Done:     {total_rows:>12,} rows loaded  ({elapsed:.1f}s)")

    else:
        # --- Single load for small files ---
        df = pd.read_csv(filepath)
        df.to_sql(table_name, engine, if_exists="replace", index=False)
        total_rows = len(df)

    elapsed = time.time() - start

    # --- Verify row count in DB ---
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
        db_count = result.scalar()

    if db_count == total_rows:
        print(f"  ✔ Verified: {db_count:,} rows in {table_name} ({elapsed:.1f}s)")
    else:
        print(f"  ⚠ Row count mismatch! CSV: {total_rows:,} vs DB: {db_count:,}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 55)
    print("  Bronze Layer Ingest — Retail Sales Data")
    print("=" * 55)

    load_env()
    engine = get_engine()

    overall_start = time.time()

    for filename, config in DATASETS.items():
        filepath = DATA_DIR / filename
        ingest_file(filepath, config["table"], engine, config["chunksize"])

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
