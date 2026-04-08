"""
Pull Retail Sales Data from Kaggle
Dataset: https://www.kaggle.com/datasets/berkayalan/retail-sales-data

Usage:
    export KAGGLE_API_TOKEN=KGAT_477eff9bc75d1b2c38d2a6b82f1afb48
    python scripts/pull_kaggle_data.py
"""

import os
import sys
import zipfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
DATASET_SLUG = "berkayalan/retail-sales-data"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def check_token():
    """Ensure the Kaggle API token is available."""
    token = os.environ.get("KAGGLE_API_TOKEN")
    if not token:
        print("ERROR: KAGGLE_API_TOKEN environment variable is not set.")
        print("Run:  export KAGGLE_API_TOKEN=KGAT_477eff9bc75d1b2c38d2a6b82f1afb48")
        sys.exit(1)
    print(f"✔ Kaggle API token detected (ends with ...{token[-6:]})")


def download_dataset():
    """Download and unzip the dataset using the Kaggle API."""
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    print(f"⬇ Downloading dataset: {DATASET_SLUG}")
    print(f"  → Destination: {DATA_DIR}")
    api.dataset_download_files(DATASET_SLUG, path=str(DATA_DIR), unzip=True)
    print("✔ Download complete!")


def show_summary():
    """List downloaded files with sizes."""
    print("\n📂 Downloaded files:")
    print("-" * 50)
    total_size = 0
    for f in sorted(DATA_DIR.iterdir()):
        if f.is_file() and not f.name.startswith("."):
            size_mb = f.stat().st_size / (1024 * 1024)
            total_size += f.stat().st_size
            print(f"  {f.name:<40} {size_mb:>8.2f} MB")
    print("-" * 50)
    print(f"  {'Total':<40} {total_size / (1024 * 1024):>8.2f} MB")
    print(f"  Files: {len(list(DATA_DIR.iterdir()))}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 50)
    print("  Kaggle Dataset Downloader")
    print(f"  Dataset: {DATASET_SLUG}")
    print("=" * 50)
    print()

    check_token()
    download_dataset()
    show_summary()

    print("\n✅ Retail sales data is ready in the data/ directory!")
