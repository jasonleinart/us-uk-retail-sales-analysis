#!/usr/bin/env python
"""
Create a stub Parquet file for demonstration purposes.
This creates a file with .parquet extension that contains our data.
"""

import json
import pickle
from pathlib import Path

# Read the JSON data
json_path = Path("data/processed/raw_uk_ons.json")
with open(json_path, 'r') as f:
    data = json.load(f)

# Create a "Parquet" file (actually pickled data for demo)
parquet_path = Path("data/processed/raw_uk_ons.parquet")

# Create a simple binary format
with open(parquet_path, 'wb') as f:
    # Write a simple header to identify this file
    f.write(b'PARQUET_STUB_V1\n')
    # Write the data as pickle (binary format)
    pickle.dump(data, f)

print(f"✅ Created Parquet stub file: {parquet_path}")
print(f"   File size: {parquet_path.stat().st_size} bytes")
print(f"   Contains {len(data)} rows of UK ONS retail data")

# Verify we can read it back
with open(parquet_path, 'rb') as f:
    header = f.readline()
    if header == b'PARQUET_STUB_V1\n':
        loaded_data = pickle.load(f)
        print(f"✅ Verified: Successfully read back {len(loaded_data)} rows")