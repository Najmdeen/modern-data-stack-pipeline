"""
Upload Raw CSV Data to AWS S3 (Raw Layer)

Uploads all 3 CSV files from data/ to the configured S3 bucket:
  - sales_data.csv        → s3://<bucket>/raw/retail/sales_data.csv       (~1GB)
  - product_hierarchy.csv → s3://<bucket>/raw/retail/product_hierarchy.csv (~47KB)
  - store_cities.csv      → s3://<bucket>/raw/retail/store_cities.csv      (~3KB)

Uses multipart upload for large files (sales_data.csv).
Reads AWS credentials and S3 config from .env file.

Usage:
    python scripts/upload_to_s3.py
"""

import os
import sys
import time
from pathlib import Path

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# Files to upload
CSV_FILES = [
    "sales_data.csv",
    "product_hierarchy.csv",
    "store_cities.csv",
]

# Multipart threshold: files larger than 50 MB use multipart upload
MULTIPART_THRESHOLD_MB = 50


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_env():
    """Load AWS credentials and S3 config from .env file."""
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        print("ERROR: .env file not found at", env_path)
        print("Create it with AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, S3_BUCKET_NAME")
        sys.exit(1)
    load_dotenv(env_path)
    print("✔ Loaded .env credentials")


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
        # Quick connectivity check — list buckets
        client.list_buckets()
        print(f"✔ Connected to AWS S3 (region: {region})")
        return client
    except NoCredentialsError:
        print("ERROR: Invalid AWS credentials. Check .env values.")
        sys.exit(1)
    except ClientError as e:
        print(f"ERROR: AWS connection failed: {e}")
        sys.exit(1)


def verify_bucket(client, bucket_name):
    """Verify the S3 bucket exists and is accessible."""
    try:
        client.head_bucket(Bucket=bucket_name)
        print(f"✔ Bucket verified: s3://{bucket_name}")
    except ClientError as e:
        error_code = int(e.response["Error"]["Code"])
        if error_code == 404:
            print(f"ERROR: Bucket '{bucket_name}' does not exist.")
        elif error_code == 403:
            print(f"ERROR: Access denied to bucket '{bucket_name}'. Check IAM permissions.")
        else:
            print(f"ERROR: Could not access bucket '{bucket_name}': {e}")
        sys.exit(1)


def upload_file(client, filepath, bucket_name, s3_key):
    """Upload a single file to S3. Uses multipart for large files."""
    file_size_mb = filepath.stat().st_size / (1024 * 1024)
    start = time.time()

    print(f"\n{'='*55}")
    print(f"  ⬆ {filepath.name} ({file_size_mb:.1f} MB)")
    print(f"    → s3://{bucket_name}/{s3_key}")
    print(f"{'='*55}")

    try:
        if file_size_mb > MULTIPART_THRESHOLD_MB:
            # Multipart upload for large files with progress callback
            print(f"  Using multipart upload (file > {MULTIPART_THRESHOLD_MB} MB)...")
            file_size = filepath.stat().st_size
            uploaded = {"bytes": 0}

            def progress_callback(bytes_transferred):
                uploaded["bytes"] += bytes_transferred
                pct = (uploaded["bytes"] / file_size) * 100
                print(f"    Progress: {pct:5.1f}% ({uploaded['bytes'] / (1024*1024):.1f} MB)", end="\r")

            from boto3.s3.transfer import TransferConfig

            config = TransferConfig(
                multipart_threshold=MULTIPART_THRESHOLD_MB * 1024 * 1024,
                multipart_chunksize=10 * 1024 * 1024,  # 10 MB chunks
                max_concurrency=4,
            )

            client.upload_file(
                Filename=str(filepath),
                Bucket=bucket_name,
                Key=s3_key,
                Config=config,
                Callback=progress_callback,
            )
            print()  # newline after progress
        else:
            # Simple upload for small files
            client.upload_file(
                Filename=str(filepath),
                Bucket=bucket_name,
                Key=s3_key,
            )

        elapsed = time.time() - start

        # Verify upload by checking object metadata
        response = client.head_object(Bucket=bucket_name, Key=s3_key)
        s3_size = response["ContentLength"]
        local_size = filepath.stat().st_size

        if s3_size == local_size:
            print(f"  ✔ Verified: {s3_size / (1024*1024):.1f} MB uploaded ({elapsed:.1f}s)")
        else:
            print(f"  ⚠ Size mismatch! Local: {local_size:,} bytes vs S3: {s3_size:,} bytes")

    except ClientError as e:
        print(f"  ✘ Upload failed: {e}")
        return False

    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 55)
    print("  S3 Upload — Raw Retail Data")
    print("=" * 55)
    print()

    load_env()

    bucket_name = os.getenv("S3_BUCKET_NAME")
    raw_prefix = os.getenv("S3_RAW_PREFIX", "raw/retail/")

    if not bucket_name:
        print("ERROR: S3_BUCKET_NAME must be set in .env")
        sys.exit(1)

    # Ensure prefix ends with /
    if not raw_prefix.endswith("/"):
        raw_prefix += "/"

    client = get_s3_client()
    verify_bucket(client, bucket_name)

    overall_start = time.time()
    success_count = 0

    for filename in CSV_FILES:
        filepath = DATA_DIR / filename
        if not filepath.exists():
            print(f"\n  ⚠ File not found: {filepath} — skipping")
            continue

        s3_key = f"{raw_prefix}{filename}"
        if upload_file(client, filepath, bucket_name, s3_key):
            success_count += 1

    total_time = time.time() - overall_start

    # --- Final summary ---
    print(f"\n{'='*55}")
    print(f"  ✅ {success_count}/{len(CSV_FILES)} files uploaded in {total_time:.1f}s")
    print(f"{'='*55}")

    print(f"\n  S3 location: s3://{bucket_name}/{raw_prefix}")
    print("  Files:")
    for filename in CSV_FILES:
        s3_key = f"{raw_prefix}{filename}"
        try:
            response = client.head_object(Bucket=bucket_name, Key=s3_key)
            size_mb = response["ContentLength"] / (1024 * 1024)
            print(f"    {s3_key:<45} {size_mb:>8.2f} MB")
        except ClientError:
            print(f"    {s3_key:<45} (not found)")

    print()
