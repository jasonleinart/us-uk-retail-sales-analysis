#!/usr/bin/env python3
"""
Preview and validate the EDA visualizations.
"""

import sys
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from analysis.descriptive_stats import RetailDataAnalyzer


def create_simple_preview_plots():
    """Create simple matplotlib preview plots."""
    # Load data
    data_path = project_root / 'data' / 'processed' / 'harmonized' / 'fact_retail_harmonized.parquet'
    data = pd.read_parquet(data_path)
    data['period'] = pd.to_datetime(data['period'])
    
    # Create preview directory
    preview_dir = project_root / 'data' / 'processed' / 'eda_outputs' / 'preview_plots'
    preview_dir.mkdir(exist_ok=True)
    
    # 1. Time Series Overview
    fig, axes = plt.subplots(2, 1, figsize=(12, 8))
    
    # Plot each country/series
    for country in data['country'].unique():
        for series in data['series_kind'].unique():
            subset = data[(data['country'] == country) & (data['series_kind'] == series)].copy()
            if len(subset) > 0:
                subset = subset.sort_values('period')
                color = 'blue' if country == 'UK' else 'orange'
                
                # Native values
                axes[0].plot(subset['period'], subset['value_native'], 
                           marker='o', label=f'{country} {series}', color=color, linewidth=2)
                
                # YoY growth (where available)
                yoy_data = subset.dropna(subset=['yoy_pct'])
                if len(yoy_data) > 0:
                    axes[1].plot(yoy_data['period'], yoy_data['yoy_pct'] * 100, 
                               marker='o', label=f'{country} {series} YoY', color=color, linewidth=2)
    
    axes[0].set_title('Retail Sales Values Over Time', fontsize=14, fontweight='bold')
    axes[0].set_ylabel('Value')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    
    axes[1].set_title('Year-over-Year Growth (%)', fontsize=14, fontweight='bold')
    axes[1].set_ylabel('YoY Growth (%)')
    axes[1].set_xlabel('Period')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)
    axes[1].axhline(y=0, color='red', linestyle='--', alpha=0.5)
    
    plt.tight_layout()
    plt.savefig(preview_dir / 'time_series_overview.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 2. Data Summary Statistics
    analyzer = RetailDataAnalyzer(data)
    stats = analyzer.get_descriptive_statistics()
    
    # Create summary statistics plot
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # Plot summary statistics for each country
    for i, country in enumerate(data['country'].unique()):
        country_data = data[data['country'] == country]
        
        # Distribution of values
        series_data = country_data['value_native'].dropna()
        if len(series_data) > 0:
            axes[i, 0].hist(series_data, bins=10, alpha=0.7, color='blue' if country == 'UK' else 'orange')
            axes[i, 0].set_title(f'{country} - Value Distribution')
            axes[i, 0].set_xlabel('Value')
            axes[i, 0].set_ylabel('Frequency')
        
        # MoM growth distribution
        mom_data = country_data['mom_pct'].dropna() * 100
        if len(mom_data) > 0:
            axes[i, 1].hist(mom_data, bins=10, alpha=0.7, color='blue' if country == 'UK' else 'orange')
            axes[i, 1].set_title(f'{country} - MoM Growth Distribution')
            axes[i, 1].set_xlabel('MoM Growth (%)')
            axes[i, 1].set_ylabel('Frequency')
            axes[i, 1].axvline(x=0, color='red', linestyle='--', alpha=0.5)
    
    plt.tight_layout()
    plt.savefig(preview_dir / 'distribution_analysis.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 3. Monthly Seasonality Pattern
    fig, ax = plt.subplots(1, 1, figsize=(12, 6))
    
    # Extract month and calculate monthly averages
    data['month'] = data['period'].dt.month
    monthly_avg = data.groupby(['country', 'series_kind', 'month'])['value_native'].mean().reset_index()
    
    for country in monthly_avg['country'].unique():
        country_data = monthly_avg[monthly_avg['country'] == country]
        for series in country_data['series_kind'].unique():
            series_data = country_data[country_data['series_kind'] == series]
            color = 'blue' if country == 'UK' else 'orange'
            ax.plot(series_data['month'], series_data['value_native'], 
                   marker='o', label=f'{country} {series}', color=color, linewidth=2)
    
    ax.set_title('Monthly Seasonal Patterns', fontsize=14, fontweight='bold')
    ax.set_xlabel('Month')
    ax.set_ylabel('Average Value')
    ax.set_xticks(range(1, 13))
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(preview_dir / 'seasonal_patterns.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return preview_dir


def main():
    """Main execution function."""
    print("Creating preview visualizations...")
    
    # Create preview plots
    preview_dir = create_simple_preview_plots()
    
    print(f"Preview plots created in: {preview_dir}")
    
    # List all visualization files
    viz_dir = project_root / 'data' / 'processed' / 'eda_outputs' / 'visualizations'
    print(f"\nGenerated visualization files:")
    for file in sorted(viz_dir.glob('*')):
        size_mb = file.stat().st_size / (1024 * 1024)
        print(f"  - {file.name} ({size_mb:.1f} MB)")
    
    # Show data summary
    data_path = project_root / 'data' / 'processed' / 'harmonized' / 'fact_retail_harmonized.parquet'
    data = pd.read_parquet(data_path)
    
    print(f"\nData Summary:")
    print(f"  - Total observations: {len(data):,}")
    print(f"  - Countries: {', '.join(data['country'].unique())}")
    print(f"  - Series types: {', '.join(data['series_kind'].unique())}")
    print(f"  - Date range: {data['period'].min().strftime('%Y-%m')} to {data['period'].max().strftime('%Y-%m')}")
    
    print("\nSample data:")
    print(data[['country', 'period', 'series_kind', 'value_native', 'yoy_pct', 'mom_pct']].head(10).to_string())
    
    print("\nPreview visualizations completed successfully!")


if __name__ == "__main__":
    main()