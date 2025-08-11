#!/usr/bin/env python
"""
Debug Census API response to understand format.
"""

import sys
import json
import requests
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

api_key = '9a844decea4a277b599c548873720b1485f33e68'
base_url = 'https://api.census.gov/data/timeseries/eits/marts'

# Try a simple query first
params = {
    'get': 'cell_value,time_slot_id,category_code,data_type_code,seasonally_adj',
    'for': 'us:*',
    'category_code': '44X72',  # Retail & food services
    'data_type_code': 'SM',  # Sales Monthly
    'time': 'from 2024-01 to 2024-03',
    'key': api_key
}

print('Testing Census API...')
print(f'URL: {base_url}')
print(f'Params: {json.dumps(params, indent=2)}')
print('=' * 60)

try:
    response = requests.get(base_url, params=params, timeout=30)
    print(f'Status Code: {response.status_code}')
    
    if response.status_code == 200:
        data = response.json()
        print(f'Response has {len(data)} rows')
        
        if data:
            print('\nFirst 5 rows:')
            for i, row in enumerate(data[:5]):
                print(f'  Row {i}: {row}')
        
        # Save for inspection
        with open('debug_census_response.json', 'w') as f:
            json.dump(data, f, indent=2)
        print('\nFull response saved to debug_census_response.json')
    else:
        print(f'Error: {response.text}')
        
except Exception as e:
    print(f'Error: {e}')
    import traceback
    traceback.print_exc()