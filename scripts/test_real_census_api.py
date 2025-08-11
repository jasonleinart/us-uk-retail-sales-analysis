#!/usr/bin/env python
"""
Test Census API with real API key.
"""

import sys
import yaml
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from ingestion.us_census_api import fetch, validate_schema

# Load config
with open('configs/config.yaml', 'r') as f:
    config = yaml.safe_load(f)

print('Testing Census API with REAL API key...')
print('=' * 60)

# Your API key
api_key = '9a844decea4a277b599c548873720b1485f33e68'

try:
    # Fetch real data from Census API
    df = fetch(
        config, 
        api_key=api_key,
        start_date='2023-01',
        end_date='2024-06',
        use_mock=False
    )
    
    print(f'✅ Successfully fetched {len(df)} rows from Census API')
    print(f'Period range: {df["period"].min()} to {df["period"].max()}')
    
    print('\nFirst 5 rows:')
    print(df[['period', 'value', 'sa_flag', 'unit']].head())
    
    print('\nLast 5 rows:')
    print(df[['period', 'value', 'sa_flag', 'unit']].tail())
    
    # Validate
    validate_schema(df)
    print('\n✅ Schema validation passed!')
    
    # Show statistics
    print('\nData Statistics:')
    print(f'  Total rows: {len(df)}')
    print(f'  Mean: ${df["value"].mean():,.2f} million')
    print(f'  Min:  ${df["value"].min():,.2f} million') 
    print(f'  Max:  ${df["value"].max():,.2f} million')
    
    print('\n✅ Real Census API data successfully retrieved!')
    
except Exception as e:
    print(f'\n❌ Error: {e}')
    import traceback
    traceback.print_exc()