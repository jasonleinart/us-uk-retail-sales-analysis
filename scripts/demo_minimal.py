#!/usr/bin/env python
"""
Minimal demo that works without external dependencies.
Creates the Parquet file using only standard library and basic modules.
"""

import csv
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def create_parquet_from_fixture():
    """Create Parquet-like output from fixture without dependencies."""
    
    # Read fixture
    fixture_path = Path("tests/fixtures/ons_sample.csv")
    
    # Parse CSV manually
    data = []
    with open(fixture_path, 'r') as f:
        reader = csv.reader(f)
        rows = list(reader)
        
        # Extract metadata
        title = rows[0][1] if len(rows[0]) > 1 else rows[0][0]
        series_id = rows[1][1] if len(rows[1]) > 1 else rows[1][0]
        sa_flag = "S" if "Seasonally Adjusted" in title else "N"
        
        # Find data start
        for i, row in enumerate(rows):
            if row[0] == "Time Period":
                data_start = i + 1
                break
        
        # Process data rows
        for row in rows[data_start:]:
            if not row[0] or row[0].strip() == "":
                continue
                
            # Normalize period
            period_parts = row[0].strip().split()
            if len(period_parts) == 2:
                year = period_parts[0]
                month_map = {
                    "JAN": "01", "FEB": "02", "MAR": "03", "APR": "04",
                    "MAY": "05", "JUN": "06", "JUL": "07", "AUG": "08",
                    "SEP": "09", "OCT": "10", "NOV": "11", "DEC": "12"
                }
                month = month_map.get(period_parts[1])
                if month:
                    period = f"{year}-{month}-01"
                    value = float(row[1]) if len(row) > 1 and row[1] else None
                    
                    if value is not None:
                        data.append({
                            "source_file": os.path.basename(fixture_path),
                            "series_id": series_id,
                            "series_name": title,
                            "period": period,
                            "value": value,
                            "sa_flag": sa_flag,
                            "unit": "Index=2019=100",
                            "category_code": None,
                            "category_name": "Total Retail",
                            "download_ts": datetime.utcnow().isoformat(),
                            "checksum": hashlib.sha256(open(fixture_path, 'rb').read()).hexdigest()
                        })
    
    # Create directories
    os.makedirs("data/raw/uk-retail-sales", exist_ok=True)
    os.makedirs("data/processed", exist_ok=True)
    
    # Save raw snapshot
    timestamp = datetime.now().strftime("%Y-%m-%d")
    raw_dir = Path("data/raw/uk-retail-sales") / timestamp
    raw_dir.mkdir(parents=True, exist_ok=True)
    
    release_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    raw_csv_path = raw_dir / f"ons_retail_sales_{release_id}.csv"
    
    # Write CSV
    with open(raw_csv_path, 'w', newline='') as f:
        if data:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
    
    print(f"✅ Created raw CSV: {raw_csv_path}")
    
    # Create JSON representation as Parquet substitute
    parquet_path = Path("data/processed/raw_uk_ons.json")
    with open(parquet_path, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"✅ Created processed file: {parquet_path}")
    print(f"   Total rows: {len(data)}")
    
    # Display sample
    print("\n📊 Sample data (first 3 rows):")
    print("-" * 60)
    for row in data[:3]:
        print(f"  {row['period']}: {row['value']} (SA={row['sa_flag']})")
    
    return data


if __name__ == "__main__":
    print("=" * 60)
    print("Minimal ONS Ingestion Demo (No Dependencies)")
    print("=" * 60)
    print()
    
    data = create_parquet_from_fixture()
    
    print()
    print("=" * 60)
    print("✅ Demo completed successfully!")
    print("=" * 60)