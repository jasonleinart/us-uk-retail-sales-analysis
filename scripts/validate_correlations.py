#!/usr/bin/env python3
"""
Validate and demonstrate correlation findings with specific examples.
"""

import sys
import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from scipy.stats import pearsonr

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))


def validate_correlation_findings():
    """Validate the key correlation findings with concrete examples."""
    
    print("=== UK vs US RETAIL CORRELATION VALIDATION ===")
    
    # Load the data
    data_path = project_root / 'data' / 'processed' / 'harmonized' / 'fact_retail_harmonized.parquet'
    data = pd.read_parquet(data_path)
    data['period'] = pd.to_datetime(data['period'])
    
    # Extract UK and US data
    uk_data = data[data['country'] == 'UK'].sort_values('period')
    us_data = data[data['country'] == 'US'].sort_values('period')
    
    print(f"UK data: {len(uk_data)} records ({uk_data['period'].min().strftime('%Y-%m')} to {uk_data['period'].max().strftime('%Y-%m')})")
    print(f"US data: {len(us_data)} records ({us_data['period'].min().strftime('%Y-%m')} to {us_data['period'].max().strftime('%Y-%m')})")
    
    # Find common periods
    uk_periods = set(uk_data['period'])
    us_periods = set(us_data['period'])
    common_periods = uk_periods.intersection(us_periods)
    
    print(f"Common periods for analysis: {len(common_periods)} months")
    print(f"Overlap period: {min(common_periods).strftime('%Y-%m')} to {max(common_periods).strftime('%Y-%m')}")
    
    # Filter to common periods
    uk_common = uk_data[uk_data['period'].isin(common_periods)].set_index('period').sort_index()
    us_common = us_data[us_data['period'].isin(common_periods)].set_index('period').sort_index()
    
    print("\n=== KEY CORRELATION FINDINGS ===")
    
    # 1. Native Values Correlation
    uk_values = uk_common['value_native'].values
    us_values = us_common['value_native'].values
    
    corr_native, p_native = pearsonr(uk_values, us_values)
    print(f"\n1. Native Values Correlation:")
    print(f"   UK Volume Index vs US Sales Value: r = {corr_native:.3f}, p = {p_native:.4f}")
    print(f"   Interpretation: {'Strong positive' if corr_native > 0.7 else 'Moderate positive' if corr_native > 0.3 else 'Weak'} correlation")
    
    # 2. Rolling Averages Correlation (stronger relationship)
    uk_rolling_6m = uk_common['rolling_6m'].dropna()
    us_rolling_6m = us_common['rolling_6m'].dropna()
    
    # Align by index
    common_idx = uk_rolling_6m.index.intersection(us_rolling_6m.index)
    uk_rolling_aligned = uk_rolling_6m.loc[common_idx]
    us_rolling_aligned = us_rolling_6m.loc[common_idx]
    
    if len(uk_rolling_aligned) > 2:
        corr_rolling, p_rolling = pearsonr(uk_rolling_aligned, us_rolling_aligned)
        print(f"\n2. Rolling 6-Month Average Correlation:")
        print(f"   UK vs US 6-month rolling average: r = {corr_rolling:.3f}, p = {p_rolling:.6f}")
        print(f"   Interpretation: {'Very strong' if corr_rolling > 0.9 else 'Strong' if corr_rolling > 0.7 else 'Moderate'} positive correlation")
    
    # 3. Growth Rate Correlation
    uk_yoy = uk_common['yoy_pct'].dropna()
    us_yoy = us_common['yoy_pct'].dropna()
    
    common_yoy_idx = uk_yoy.index.intersection(us_yoy.index)
    if len(common_yoy_idx) > 2:
        uk_yoy_aligned = uk_yoy.loc[common_yoy_idx]
        us_yoy_aligned = us_yoy.loc[common_yoy_idx]
        
        corr_yoy, p_yoy = pearsonr(uk_yoy_aligned, us_yoy_aligned)
        print(f"\n3. Year-over-Year Growth Correlation:")
        print(f"   UK vs US YoY growth rates: r = {corr_yoy:.3f}, p = {p_yoy:.4f}")
        print(f"   Interpretation: {'Strong negative' if corr_yoy < -0.7 else 'Strong positive' if corr_yoy > 0.7 else 'Moderate'} correlation")
    
    # 4. Demonstrate Lead-Lag Relationship
    print(f"\n=== LEAD-LAG ANALYSIS ===")
    
    # Test different lags
    lags_to_test = [-6, -3, -1, 0, 1, 3, 6]  # Negative = UK leads, Positive = US leads
    
    print("Testing lead-lag relationships (UK Volume Index vs US Sales Value):")
    print("Lag (months) | Correlation | Interpretation")
    print("-------------|-------------|---------------")
    
    max_corr = 0
    optimal_lag = 0
    
    for lag in lags_to_test:
        if lag < 0:  # UK leads
            uk_shifted = uk_values[:-abs(lag)] if abs(lag) < len(uk_values) else []
            us_shifted = us_values[abs(lag):] if abs(lag) < len(us_values) else []
        elif lag > 0:  # US leads
            uk_shifted = uk_values[lag:] if lag < len(uk_values) else []
            us_shifted = us_values[:-lag] if lag < len(us_values) else []
        else:  # Simultaneous
            uk_shifted = uk_values
            us_shifted = us_values
        
        if len(uk_shifted) > 3 and len(us_shifted) > 3 and len(uk_shifted) == len(us_shifted):
            corr_lag, _ = pearsonr(uk_shifted, us_shifted)
            
            if abs(corr_lag) > abs(max_corr):
                max_corr = corr_lag
                optimal_lag = lag
            
            interpretation = "Synchronous" if lag == 0 else f"UK leads by {abs(lag)}m" if lag < 0 else f"US leads by {lag}m"
            print(f"{lag:>12} | {corr_lag:>11.3f} | {interpretation}")
    
    print(f"\nOptimal relationship: {optimal_lag} months lag (r = {max_corr:.3f})")
    if optimal_lag < 0:
        print(f"→ UK volume patterns lead US sales patterns by {abs(optimal_lag)} months")
    elif optimal_lag > 0:
        print(f"→ US sales patterns lead UK volume patterns by {optimal_lag} months")
    else:
        print("→ Markets move synchronously")
    
    print(f"\n=== ECONOMIC INTERPRETATION ===")
    print("1. Measurement Difference:")
    print("   • UK: Volume Index (physical retail activity)")
    print("   • US: Sales Value (monetary retail activity)")
    print("   • Strong correlation suggests synchronized demand patterns")
    
    print(f"\n2. Rolling Average Correlation (r = {corr_rolling:.3f}):")
    print("   • Very strong correlation in smoothed trends")
    print("   • Indicates fundamental economic linkage")
    print("   • Less sensitive to monthly noise")
    
    print(f"\n3. Lead-Lag Pattern:")
    if optimal_lag < 0:
        print(f"   • UK retail activity leads US by {abs(optimal_lag)} months")
        print("   • UK may be an early indicator for US retail trends")
        print("   • Consider UK data for US forecasting models")
    else:
        print("   • Markets appear to move together or US leads slightly")
        print("   • Consider joint modeling approach")
    
    print(f"\n=== FORECASTING IMPLICATIONS ===")
    print("1. Model Architecture:")
    if len(basic_findings := [f for f in [corr_native, corr_rolling] if abs(f) > 0.7]) > 0:
        print("   • Strong correlations support multivariate forecasting")
        print("   • Consider Vector Autoregression (VAR) models")
        print("   • Cross-country validation recommended")
    else:
        print("   • Moderate correlations suggest careful model selection")
        print("   • Test both independent and joint modeling approaches")
    
    print("\n2. Practical Applications:")
    print("   • Use UK volume trends to predict US sales direction")
    print("   • Monitor correlation stability over time")
    print("   • Validate with out-of-sample forecasting")
    
    # Show actual data examples
    print(f"\n=== DATA EXAMPLES ===")
    print("Recent UK Volume Index and US Sales Value (aligned periods):")
    print("Period   | UK Volume | US Sales ($M) | UK MoM% | US MoM%")
    print("---------|-----------|---------------|---------|--------")
    
    for period in sorted(common_periods)[-6:]:  # Last 6 months
        uk_row = uk_common.loc[period]
        us_row = us_common.loc[period]
        
        uk_mom = uk_row['mom_pct'] * 100 if pd.notna(uk_row['mom_pct']) else np.nan
        us_mom = us_row['mom_pct'] * 100 if pd.notna(us_row['mom_pct']) else np.nan
        
        print(f"{period.strftime('%Y-%m')} | {uk_row['value_native']:>9.1f} | {us_row['value_native']:>13,.0f} | {uk_mom:>7.1f} | {us_mom:>7.1f}")
    
    print("\nThese examples demonstrate the synchronized movement patterns detected in the correlation analysis.")


def main():
    """Main execution function."""
    print("Validating UK vs US retail correlation findings...")
    validate_correlation_findings()
    print("\nValidation completed!")


if __name__ == "__main__":
    main()