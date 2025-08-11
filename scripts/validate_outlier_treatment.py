#!/usr/bin/env python3
"""
Validate and compare outlier treatment effectiveness.
"""

import sys
import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))


def compare_datasets():
    """Compare original and treated datasets."""
    
    # Load datasets
    original_path = project_root / 'data' / 'processed' / 'harmonized' / 'fact_retail_harmonized.parquet'
    flag_path = project_root / 'data' / 'processed' / 'outlier_analysis' / 'fact_retail_harmonized_flag_only.parquet'
    winsorize_path = project_root / 'data' / 'processed' / 'outlier_analysis' / 'fact_retail_harmonized_winsorize.parquet'
    interpolate_path = project_root / 'data' / 'processed' / 'outlier_analysis' / 'fact_retail_harmonized_interpolate.parquet'
    
    original_data = pd.read_parquet(original_path)
    flag_data = pd.read_parquet(flag_path)
    winsorize_data = pd.read_parquet(winsorize_path)
    interpolate_data = pd.read_parquet(interpolate_path)
    
    print("=== DATASET COMPARISON ===")
    print(f"Original dataset: {len(original_data)} records")
    print(f"Flag-only dataset: {len(flag_data)} records")
    print(f"Winsorize dataset: {len(winsorize_data)} records") 
    print(f"Interpolate dataset: {len(interpolate_data)} records")
    
    # Check for outlier flags
    if 'outlier_flag' in flag_data.columns:
        outlier_count = flag_data['outlier_flag'].sum()
        print(f"Outlier flags added: {outlier_count}")
    
    print("\n=== VALUE COMPARISON FOR OUTLIER PERIODS ===")
    
    # Check specific outlier periods
    outlier_periods = [
        ('UK', 'volume_index', '2023-04-01'),
        ('US', 'sales_value', '2024-01-01')
    ]
    
    for country, series, period_str in outlier_periods:
        period = pd.to_datetime(period_str)
        
        # Get values from each dataset
        original_val = get_value(original_data, country, series, period, 'mom_pct')
        flag_val = get_value(flag_data, country, series, period, 'mom_pct')
        winsorize_val = get_value(winsorize_data, country, series, period, 'mom_pct')
        interpolate_val = get_value(interpolate_data, country, series, period, 'mom_pct')
        
        print(f"\n{country} {series} {period_str} MoM %:")
        print(f"  Original:    {original_val:.6f}")
        print(f"  Flag-only:   {flag_val:.6f}")
        print(f"  Winsorize:   {winsorize_val:.6f}")
        print(f"  Interpolate: {interpolate_val:.6f}")
        
        # Check outlier flag
        flag_status = get_value(flag_data, country, series, period, 'outlier_flag')
        print(f"  Outlier flag: {flag_status}")


def get_value(data, country, series, period, column):
    """Helper function to get specific value from dataset."""
    mask = (
        (data['country'] == country) &
        (data['series_kind'] == series) &
        (data['period'] == period)
    )
    
    matching = data[mask]
    if len(matching) == 0:
        return np.nan
    
    return matching.iloc[0][column] if column in matching.columns else np.nan


def main():
    """Main execution function."""
    print("Validating outlier treatment effectiveness...")
    compare_datasets()
    print("\nValidation completed!")


if __name__ == "__main__":
    main()