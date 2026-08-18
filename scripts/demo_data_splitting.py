#!/usr/bin/env python3
"""
Time-Series Data Splitting Demo

Demonstrates various time-series aware data splitting strategies using
UK vs US retail data, showing how different approaches affect validation
and model evaluation.

This script validates the splitting framework and provides guidance
for selecting appropriate splitting strategies based on data characteristics
and modeling objectives.

Author: AI Business Intelligence Assistant  
Date: 2025-08-11
"""

import sys
import os
from pathlib import Path
import pandas as pd
import numpy as np
import json
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from analysis_toolkit.forecast.data_split import (
    SplitConfig, SplitterFactory, create_multi_series_splits,
    analyze_split_characteristics, save_splits_metadata
)

import warnings
warnings.filterwarnings('ignore')


def load_retail_data() -> dict:
    """Load UK and US retail data for splitting demonstration."""
    
    print("📊 Loading UK vs US retail data...")
    
    # Check if harmonized data exists
    harmonized_path = Path('data/processed/outlier_analysis/fact_retail_harmonized_flag_only.parquet')
    
    if harmonized_path.exists():
        print("✓ Loading real harmonized data")
        
        data = pd.read_parquet(harmonized_path)
        data['period'] = pd.to_datetime(data['period'])
        
        # Extract UK and US series
        uk_mask = (data['country'] == 'UK') & (data['series_kind'] == 'volume_index') & (data['sa_flag'] == 'S')
        us_mask = (data['country'] == 'US') & (data['series_kind'] == 'sales_value') & (data['sa_flag'] == 'S')
        
        uk_data = data[uk_mask].set_index('period')['value_native'].sort_index()
        us_data = data[us_mask].set_index('period')['value_native'].sort_index()
        
        # Add metadata
        uk_data.name = 'UK_volume_index'
        us_data.name = 'US_sales_value'
        
        return {'UK_volume_index': uk_data, 'US_sales_value': us_data}
    
    else:
        print("⚠️  Real data not found, creating synthetic data for demo")
        return create_synthetic_retail_data()


def create_synthetic_retail_data() -> dict:
    """Create synthetic retail data with realistic characteristics."""
    
    # Create 24 months of data to demonstrate splitting strategies
    start_date = '2022-01-01'
    periods = 24
    dates = pd.date_range(start=start_date, periods=periods, freq='MS')
    
    # UK data (volume index)
    uk_base = 118
    uk_trend = np.linspace(0, uk_base * 0.04, periods)  # 4% growth over 2 years
    uk_seasonal = uk_base * 0.02 * np.sin(2 * np.pi * np.arange(periods) / 12)
    uk_noise = np.random.normal(0, uk_base * 0.01, periods)
    uk_values = uk_base + uk_trend + uk_seasonal + uk_noise
    
    uk_series = pd.Series(uk_values, index=dates, name='UK_volume_index')
    
    # US data (sales value) - correlated with UK but different scale
    us_base = 670000
    us_trend = np.linspace(0, us_base * 0.03, periods)  # 3% growth
    us_seasonal = us_base * 0.015 * np.sin(2 * np.pi * np.arange(periods) / 12 + 0.2)  # Slight phase shift
    
    # Add UK correlation with 1-month lag (as found in analysis)
    uk_influence = np.zeros(periods)
    for i in range(1, periods):
        uk_normalized = (uk_values[i-1] - uk_base) / uk_base
        uk_influence[i] = us_base * 0.02 * uk_normalized  # 2% influence
    
    us_noise = np.random.normal(0, us_base * 0.015, periods)  # Higher volatility
    us_values = us_base + us_trend + us_seasonal + uk_influence + us_noise
    
    us_series = pd.Series(us_values, index=dates, name='US_sales_value')
    
    return {'UK_volume_index': uk_series, 'US_sales_value': us_series}


def demo_splitting_strategies(data_dict: dict):
    """Demonstrate different splitting strategies."""
    
    print("\\n🔪 DEMONSTRATING SPLITTING STRATEGIES")
    print("=" * 60)
    
    # Take UK data for demonstrations
    uk_data = data_dict['UK_volume_index']
    print(f"Using UK data: {len(uk_data)} periods ({uk_data.index[0].strftime('%Y-%m')} to {uk_data.index[-1].strftime('%Y-%m')})")
    
    strategies = []
    
    # 1. Simple Split
    print("\\n1️⃣  SIMPLE TEMPORAL SPLIT")
    print("-" * 30)
    
    simple_config = SplitConfig(test_size=6, gap=0)
    simple_splitter = SplitterFactory.create_splitter('simple', simple_config)
    simple_splits = simple_splitter.split(uk_data)
    
    split = simple_splits[0]
    print(f"   Train: {split.train_start.strftime('%Y-%m')} to {split.train_end.strftime('%Y-%m')} ({len(split.train_data)} periods)")
    print(f"   Test:  {split.test_start.strftime('%Y-%m')} to {split.test_end.strftime('%Y-%m')} ({len(split.test_data)} periods)")
    print(f"   Gap:   {split.gap_periods} periods")
    
    strategies.append(('Simple Split', simple_splits))
    
    # 2. Rolling Origin
    print("\\n2️⃣  ROLLING ORIGIN VALIDATION")  
    print("-" * 30)
    
    rolling_config = SplitConfig(test_size=3, gap=1, min_train_size=12, step_size=2, max_splits=5)
    rolling_splitter = SplitterFactory.create_splitter('rolling_origin', rolling_config)
    rolling_splits = rolling_splitter.split(uk_data)
    
    print(f"   Created {len(rolling_splits)} splits:")
    for i, split in enumerate(rolling_splits[:3]):  # Show first 3
        print(f"   Split {i}: Train {len(split.train_data)}→{split.train_end.strftime('%Y-%m')} | Gap {split.gap_periods} | Test {len(split.test_data)} ({split.test_start.strftime('%Y-%m')})")
    if len(rolling_splits) > 3:
        print(f"   ... and {len(rolling_splits) - 3} more")
    
    strategies.append(('Rolling Origin', rolling_splits))
    
    # 3. Walk Forward
    print("\\n3️⃣  WALK-FORWARD OPTIMIZATION")
    print("-" * 30)
    
    walk_config = SplitConfig(train_size=15, test_size=2, gap=0, step_size=3, max_splits=4)
    walk_splitter = SplitterFactory.create_splitter('walk_forward', walk_config)
    walk_splits = walk_splitter.split(uk_data)
    
    print(f"   Created {len(walk_splits)} splits (fixed training window):")
    for i, split in enumerate(walk_splits):
        train_window = f"{split.train_start.strftime('%Y-%m')} to {split.train_end.strftime('%Y-%m')}"
        test_window = f"{split.test_start.strftime('%Y-%m')} to {split.test_end.strftime('%Y-%m')}"
        print(f"   Split {i}: Train[{train_window}] → Test[{test_window}]")
    
    strategies.append(('Walk Forward', walk_splits))
    
    # 4. Seasonal Split (if data is long enough)
    if len(uk_data) >= 18:
        print("\\n4️⃣  SEASONAL-AWARE SPLITTING")
        print("-" * 30)
        
        seasonal_config = SplitConfig(test_size=6, gap=0, min_train_size=12, max_splits=3)
        seasonal_splitter = SplitterFactory.create_splitter('seasonal', seasonal_config, seasonal_period=12)
        seasonal_splits = seasonal_splitter.split(uk_data)
        
        print(f"   Created {len(seasonal_splits)} seasonal splits:")
        for i, split in enumerate(seasonal_splits):
            train_seasons = len(split.train_data) / 12
            print(f"   Split {i}: {train_seasons:.1f} seasons training → {len(split.test_data)} periods test")
        
        strategies.append(('Seasonal', seasonal_splits))
    
    return strategies


def demo_cross_country_alignment(data_dict: dict):
    """Demonstrate aligned splitting for cross-country analysis."""
    
    print("\\n🌍 CROSS-COUNTRY ALIGNED SPLITTING")
    print("=" * 60)
    
    # Create aligned splits for both UK and US
    config = SplitConfig(test_size=4, gap=1, min_train_size=12, step_size=3, max_splits=3)
    
    all_splits = create_multi_series_splits(
        data_dict,
        splitter_type='rolling_origin',
        config=config
    )
    
    print(f"✓ Created aligned splits for {len(all_splits)} series")
    
    # Show alignment
    for split_id in range(len(list(all_splits.values())[0])):
        print(f"\\n   Split {split_id}:")
        for series_name, splits in all_splits.items():
            split = splits[split_id]
            train_range = f"{split.train_start.strftime('%Y-%m')} to {split.train_end.strftime('%Y-%m')}"
            test_range = f"{split.test_start.strftime('%Y-%m')} to {split.test_end.strftime('%Y-%m')}"
            print(f"     {series_name}: Train[{train_range}] → Test[{test_range}]")
    
    return all_splits


def create_splitting_visualizations(strategies: list, save_dir: str):
    """Create visualizations of different splitting strategies."""
    
    print("\\n📊 Creating splitting strategy visualizations...")
    
    save_path = Path(save_dir)
    save_path.mkdir(parents=True, exist_ok=True)
    
    n_strategies = len(strategies)
    fig, axes = plt.subplots(n_strategies, 1, figsize=(15, 3 * n_strategies))
    if n_strategies == 1:
        axes = [axes]
    
    colors = ['skyblue', 'lightcoral', 'lightgreen', 'wheat', 'lightpink']
    
    for idx, (strategy_name, splits) in enumerate(strategies):
        ax = axes[idx]
        
        # Plot each split
        for split_id, split in enumerate(splits):
            # Training period
            ax.barh(split_id, len(split.train_data), 
                   left=0, color=colors[idx % len(colors)], alpha=0.7, 
                   label='Training' if split_id == 0 else '')
            
            # Gap period (if any)
            if split.gap_periods > 0:
                ax.barh(split_id, split.gap_periods, 
                       left=len(split.train_data), color='gray', alpha=0.5,
                       label='Gap' if split_id == 0 else '')
            
            # Test period
            test_start = len(split.train_data) + split.gap_periods
            ax.barh(split_id, len(split.test_data), 
                   left=test_start, color='orange', alpha=0.7,
                   label='Testing' if split_id == 0 else '')
        
        ax.set_xlabel('Time Periods')
        ax.set_ylabel('Split ID')
        ax.set_title(f'{strategy_name} Strategy')
        ax.legend(loc='upper right')
        ax.grid(True, alpha=0.3)
        
        # Set y-axis to show split numbers
        ax.set_yticks(range(len(splits)))
        ax.set_yticklabels([f'Split {i}' for i in range(len(splits))])
    
    plt.tight_layout()
    plt.savefig(save_path / 'splitting_strategies_comparison.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # Create timeline visualization
    fig, ax = plt.subplots(figsize=(15, 8))
    
    y_pos = 0
    strategy_positions = {}
    
    for strategy_name, splits in strategies:
        strategy_positions[strategy_name] = y_pos
        
        for split_id, split in enumerate(splits):
            # Convert dates to numeric for plotting
            train_start_num = pd.Timestamp(split.train_start).value
            train_end_num = pd.Timestamp(split.train_end).value
            test_start_num = pd.Timestamp(split.test_start).value  
            test_end_num = pd.Timestamp(split.test_end).value
            
            # Training period
            ax.barh(y_pos, train_end_num - train_start_num, 
                   left=train_start_num, height=0.6,
                   color='skyblue', alpha=0.7, edgecolor='navy')
            
            # Test period
            ax.barh(y_pos, test_end_num - test_start_num,
                   left=test_start_num, height=0.6, 
                   color='orange', alpha=0.7, edgecolor='red')
            
            y_pos += 1
        
        y_pos += 0.5  # Space between strategies
    
    # Format x-axis with dates
    ax.set_xlim(left=min(pd.Timestamp(split.train_start).value 
                        for _, splits in strategies 
                        for split in splits))
    
    # Create custom tick labels
    strategy_labels = []
    strategy_ticks = []
    for strategy_name, base_pos in strategy_positions.items():
        n_splits = len([splits for name, splits in strategies if name == strategy_name][0])
        mid_pos = base_pos + (n_splits - 1) / 2
        strategy_labels.append(strategy_name)
        strategy_ticks.append(mid_pos)
    
    ax.set_yticks(strategy_ticks)
    ax.set_yticklabels(strategy_labels)
    ax.set_xlabel('Time')
    ax.set_title('Time-Series Splitting Strategies Timeline View')
    
    # Convert x-axis to dates
    ax.tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    plt.savefig(save_path / 'splitting_timeline_view.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"✓ Visualizations saved to {save_path}")


def analyze_splitting_quality(strategies: list):
    """Analyze the quality and characteristics of different splitting strategies."""
    
    print("\\n🔍 SPLITTING QUALITY ANALYSIS")
    print("=" * 60)
    
    analysis_results = {}
    
    for strategy_name, splits in strategies:
        analysis = analyze_split_characteristics(splits)
        analysis_results[strategy_name] = analysis
        
        print(f"\\n📈 {strategy_name}:")
        print(f"   • Number of splits: {analysis['n_splits']}")
        print(f"   • Training size: {analysis['statistics']['mean_train_size']:.1f} ± {analysis['statistics']['std_train_size']:.1f}")
        print(f"   • Test size: {analysis['statistics']['mean_test_size']:.1f} ± {analysis['statistics']['std_test_size']:.1f}")
        print(f"   • Temporal coverage: {analysis['temporal_coverage']['overall_start'].strftime('%Y-%m')} to {analysis['temporal_coverage']['overall_end'].strftime('%Y-%m')}")
        
        # Calculate data utilization
        total_periods = 0
        unique_train_periods = set()
        unique_test_periods = set()
        
        for split in splits:
            unique_train_periods.update(split.train_data.index)
            unique_test_periods.update(split.test_data.index)
        
        print(f"   • Training coverage: {len(unique_train_periods)} unique periods")
        print(f"   • Test coverage: {len(unique_test_periods)} unique periods")
        
        # Overlap analysis
        overlap = unique_train_periods.intersection(unique_test_periods)
        if overlap:
            print(f"   ⚠️  Data leakage risk: {len(overlap)} periods used in both train and test")
        else:
            print(f"   ✓ No data leakage detected")
    
    return analysis_results


def generate_splitting_recommendations(data_dict: dict, analysis_results: dict):
    """Generate recommendations for splitting strategy selection."""
    
    print("\\n🎯 SPLITTING STRATEGY RECOMMENDATIONS")
    print("=" * 60)
    
    # Analyze data characteristics
    uk_data = data_dict['UK_volume_index']
    us_data = data_dict['US_sales_value']
    
    data_length = len(uk_data)
    has_seasonality = True  # From our EDA
    cross_country = len(data_dict) > 1
    
    print(f"\\n📊 Data Characteristics:")
    print(f"   • Data length: {data_length} periods")
    print(f"   • Seasonality: {'Yes' if has_seasonality else 'No'}")
    print(f"   • Cross-country data: {'Yes' if cross_country else 'No'}")
    print(f"   • Date range: {uk_data.index[0].strftime('%Y-%m')} to {uk_data.index[-1].strftime('%Y-%m')}")
    
    recommendations = []
    
    # Model Selection & Hyperparameter Tuning
    if data_length >= 18:
        recommendations.append({
            'use_case': 'Model Selection & Hyperparameter Tuning',
            'recommended_strategy': 'Rolling Origin',
            'configuration': {
                'test_size': 3,
                'gap': 1,
                'min_train_size': 12,
                'step_size': 1,
                'max_splits': min(6, data_length - 15)
            },
            'rationale': 'Provides multiple validation points while respecting temporal order. Gap simulates real forecasting delay.'
        })
    
    # Final Model Evaluation  
    recommendations.append({
        'use_case': 'Final Model Evaluation',
        'recommended_strategy': 'Simple Split',
        'configuration': {
            'test_size': max(6, int(data_length * 0.2)),
            'gap': 1
        },
        'rationale': 'Single held-out test set for unbiased final performance assessment.'
    })
    
    # Cross-Country Analysis
    if cross_country:
        recommendations.append({
            'use_case': 'Cross-Country Forecasting',
            'recommended_strategy': 'Rolling Origin (Aligned)',
            'configuration': {
                'test_size': 4,
                'gap': 1,
                'min_train_size': 12,
                'step_size': 2
            },
            'rationale': 'Aligned splits ensure UK-US relationships are properly validated across time periods.'
        })
    
    # Seasonal Models
    if has_seasonality and data_length >= 24:
        recommendations.append({
            'use_case': 'Seasonal Model Validation',
            'recommended_strategy': 'Seasonal',
            'configuration': {
                'test_size': 12,
                'seasonal_period': 12,
                'min_train_size': 12
            },
            'rationale': 'Ensures training data includes complete seasonal cycles for robust seasonal pattern learning.'
        })
    
    # Production Deployment
    recommendations.append({
        'use_case': 'Production Model Retraining',
        'recommended_strategy': 'Walk Forward',
        'configuration': {
            'train_size': min(18, data_length - 6),
            'test_size': 1,
            'gap': 0,
            'step_size': 1
        },
        'rationale': 'Fixed training window mimics production retraining schedule with consistent historical depth.'
    })
    
    # Display recommendations
    for i, rec in enumerate(recommendations, 1):
        print(f"\\n{i}️⃣  {rec['use_case']}:")
        print(f"   Strategy: {rec['recommended_strategy']}")
        print(f"   Config: {rec['configuration']}")
        print(f"   Why: {rec['rationale']}")
    
    return recommendations


def save_demo_results(strategies: list, analysis_results: dict, recommendations: list, save_dir: str):
    """Save comprehensive demo results."""
    
    save_path = Path(save_dir)
    save_path.mkdir(parents=True, exist_ok=True)
    
    # Comprehensive report
    report = {
        'timestamp': datetime.now().isoformat(),
        'demo_summary': {
            'strategies_tested': len(strategies),
            'total_splits_created': sum(len(splits) for _, splits in strategies),
            'data_characteristics': 'UK vs US retail monthly data'
        },
        'strategies': {},
        'quality_analysis': analysis_results,
        'recommendations': recommendations
    }
    
    # Add strategy details
    for strategy_name, splits in strategies:
        report['strategies'][strategy_name] = {
            'n_splits': len(splits),
            'split_details': [
                {
                    'split_id': split.split_id,
                    'train_periods': len(split.train_data),
                    'test_periods': len(split.test_data),
                    'gap_periods': split.gap_periods,
                    'train_range': f"{split.train_start.strftime('%Y-%m')} to {split.train_end.strftime('%Y-%m')}",
                    'test_range': f"{split.test_start.strftime('%Y-%m')} to {split.test_end.strftime('%Y-%m')}"
                }
                for split in splits
            ]
        }
    
    # Save JSON report
    with open(save_path / 'data_splitting_demo_report.json', 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    # Save individual split metadata
    for strategy_name, splits in strategies:
        metadata_path = save_path / f'{strategy_name.lower().replace(" ", "_")}_splits_metadata.json'
        save_splits_metadata(splits, strategy_name, str(metadata_path))
    
    print(f"✓ Demo results saved to {save_path}")


def main():
    """Run comprehensive data splitting demonstration."""
    
    print("🔪 TIME-SERIES DATA SPLITTING DEMONSTRATION")
    print("=" * 70)
    print("This demo shows various time-series aware splitting strategies")
    print("optimized for UK vs US retail forecasting validation.")
    
    # Set random seed for reproducible synthetic data
    np.random.seed(42)
    
    # Results directory
    results_dir = Path('data/processed/forecasts/data_splitting_demo')
    results_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        # 1. Load data
        print("\\n📥 STEP 1: Data Loading")
        data_dict = load_retail_data()
        
        for series_name, series_data in data_dict.items():
            print(f"✓ {series_name}: {len(series_data)} periods ({series_data.index[0].strftime('%Y-%m')} to {series_data.index[-1].strftime('%Y-%m')})")
        
        # 2. Demonstrate splitting strategies
        print("\\n🔄 STEP 2: Splitting Strategies")
        strategies = demo_splitting_strategies(data_dict)
        
        # 3. Cross-country alignment
        print("\\n🔄 STEP 3: Cross-Country Alignment")
        aligned_splits = demo_cross_country_alignment(data_dict)
        
        # 4. Create visualizations
        print("\\n📊 STEP 4: Visualizations")
        viz_dir = results_dir / 'visualizations'
        create_splitting_visualizations(strategies, str(viz_dir))
        
        # 5. Quality analysis
        print("\\n🔍 STEP 5: Quality Analysis")
        analysis_results = analyze_splitting_quality(strategies)
        
        # 6. Generate recommendations
        print("\\n🎯 STEP 6: Recommendations")
        recommendations = generate_splitting_recommendations(data_dict, analysis_results)
        
        # 7. Save results
        print("\\n💾 STEP 7: Save Results")
        save_demo_results(strategies, analysis_results, recommendations, str(results_dir))
        
        # Summary
        print("\\n" + "=" * 70)
        print("📋 DEMONSTRATION SUMMARY")
        print("=" * 70)
        
        print(f"\\n✅ Successfully demonstrated {len(strategies)} splitting strategies:")
        for strategy_name, splits in strategies:
            print(f"   • {strategy_name}: {len(splits)} splits")
        
        print(f"\\n🎯 Key Recommendations:")
        for i, rec in enumerate(recommendations[:3], 1):
            print(f"   {i}. {rec['use_case']}: Use {rec['recommended_strategy']}")
        
        print(f"\\n📁 Output Files:")
        print(f"   • Demo report: {results_dir}/data_splitting_demo_report.json")
        print(f"   • Visualizations: {viz_dir}/")
        print(f"   • Split metadata: {results_dir}/*_splits_metadata.json")
        
        print(f"\\n🎉 Data splitting demonstration completed successfully!")
        print(f"The splitting framework is ready for model validation and backtesting.")
        
        # Next steps guidance
        print(f"\\n📝 Next Steps:")
        print(f"1. Integrate splitting with model backtesting framework")
        print(f"2. Run model selection using rolling-origin validation")
        print(f"3. Implement production splitting for model retraining")
        print(f"4. Monitor split performance and adapt strategies as data grows")
        
    except Exception as e:
        print(f"\\n❌ Demo failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)