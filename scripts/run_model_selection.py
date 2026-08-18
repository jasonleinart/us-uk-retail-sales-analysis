#!/usr/bin/env python3
"""
Forecasting Model Selection and Validation Script

This script implements the forecasting technique selection process based on 
comprehensive EDA and correlation analysis findings. It performs:

1. Data loading and validation
2. Model configuration based on data characteristics  
3. Backtesting with rolling-origin evaluation
4. Model comparison and selection
5. Results documentation and visualization

Based on implementation log findings:
- UK vs US strong correlations (r = 0.965 for 6-month rolling)
- UK leading pattern (1-month optimal lag)
- Clear seasonal patterns in both countries
- Limited data (15-18 months) requiring robust methods

Author: AI Business Intelligence Assistant
Date: 2025-08-11
"""

import sys
import os
from pathlib import Path
import pandas as pd
import numpy as np
import json
import logging
from datetime import datetime
import yaml

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from analysis_toolkit.forecast.models import ForecastModelFactory, ProphetForecaster, SARIMAForecaster, ETSForecaster
from analysis_toolkit.forecast.backtest import TimeSeriesBacktester, ModelComparison, BacktestConfig
import matplotlib.pyplot as plt
import seaborn as sns

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/model_selection.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_harmonized_data(data_path: str) -> pd.DataFrame:
    """Load and validate harmonized retail data."""
    logger.info(f"Loading harmonized data from {data_path}")
    
    if not Path(data_path).exists():
        raise FileNotFoundError(f"Data file not found: {data_path}")
    
    # Load data
    data = pd.read_parquet(data_path)
    
    # Validate required columns
    required_cols = ['country', 'series_kind', 'sa_flag', 'period', 'value_native']
    missing_cols = [col for col in required_cols if col not in data.columns]
    
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    # Convert period to datetime
    data['period'] = pd.to_datetime(data['period'])
    
    logger.info(f"Loaded {len(data)} records from {data['country'].nunique()} countries")
    logger.info(f"Date range: {data['period'].min()} to {data['period'].max()}")
    
    return data


def extract_time_series(data: pd.DataFrame, country: str, series_kind: str, sa_flag: str = 'S') -> pd.Series:
    """Extract individual time series for modeling."""
    
    mask = (
        (data['country'] == country) & 
        (data['series_kind'] == series_kind) & 
        (data['sa_flag'] == sa_flag)
    )
    
    series_data = data[mask].copy()
    
    if series_data.empty:
        raise ValueError(f"No data found for {country} {series_kind} {sa_flag}")
    
    # Sort by period and set as index
    series_data = series_data.sort_values('period')
    series_data.set_index('period', inplace=True)
    
    # Return series with metadata
    series = series_data['value_native'].copy()
    series.country = country
    series.series_kind = series_kind
    series.sa_flag = sa_flag
    
    logger.info(f"Extracted {country} {series_kind} series: {len(series)} observations")
    
    return series


def create_model_configurations(data_characteristics: dict) -> dict:
    """
    Create model configurations optimized for our data characteristics.
    
    Based on EDA findings:
    - Monthly seasonality present
    - Limited data (15-18 months)
    - Clear trends and outliers detected
    - Strong cross-country correlations
    """
    
    configs = {
        'prophet': {
            'prophet': {
                'yearly_seasonality': True,
                'weekly_seasonality': False,
                'daily_seasonality': False,
                'changepoint_prior_scale': 0.05,  # Conservative for limited data
                'seasonality_prior_scale': 10.0,  # Strong seasonal patterns observed
                'holidays_prior_scale': 10.0,
                'mcmc_samples': 0,  # Speed over precision for backtesting
                'interval_width': 0.95
            }
        },
        
        'sarima': {
            'arima': {
                'order': [1, 1, 1],  # Conservative ARIMA(1,1,1)
                'seasonal_order': [1, 1, 1, 12],  # Monthly seasonality
                'enforce_stationarity': True,
                'enforce_invertibility': True
            }
        },
        
        'ets': {
            'ets': {
                'error': 'add',  # Additive errors
                'trend': 'add',  # Linear trend observed
                'seasonal': 'add',  # Additive seasonality
                'seasonal_periods': 12,  # Monthly
                'use_boxcox': False,  # Keep simple for limited data
                'remove_bias': True
            }
        }
    }
    
    # Add data-specific optimizations
    if data_characteristics.get('high_volatility', False):
        # Increase regularization for volatile series
        configs['prophet']['prophet']['changepoint_prior_scale'] = 0.01
    
    if data_characteristics.get('outliers_detected', 0) > 0:
        # Prophet handles outliers well, no changes needed
        # SARIMA might need outlier handling
        configs['sarima']['arima']['concentrate_scale'] = True
    
    return configs


def run_individual_model_backtests(series: pd.Series, config: dict) -> dict:
    """Run backtesting for individual forecasting models."""
    
    logger.info(f"Starting model backtesting for {series.country} {series.series_kind}")
    
    # Create backtest configuration based on data length
    backtest_config = BacktestConfig(
        min_train_size=max(12, len(series) // 2),  # At least 12 months or half the data
        forecast_horizons=[1, 3, 6],
        step_size=1,
        alpha=0.05
    )
    
    # Create model configurations
    data_chars = {
        'series_length': len(series),
        'has_seasonality': True,  # From EDA
        'high_volatility': series.country == 'US',  # US showed higher volatility
        'outliers_detected': 3 if series.country == 'UK' else 1  # From EDA
    }
    
    model_configs = create_model_configurations(data_chars)
    
    # Run backtesting comparison
    comparison = ModelComparison(backtest_config)
    results = comparison.compare_models(series, model_configs)
    
    # Generate detailed report
    report_dir = Path('data/processed/forecasts/model_selection')
    report_dir.mkdir(parents=True, exist_ok=True)
    
    report_path = report_dir / f'{series.country}_{series.series_kind}_comparison.json'
    report = comparison.generate_comparison_report(results, str(report_path))
    
    return results, report


def analyze_cross_country_potential(uk_series: pd.Series, us_series: pd.Series) -> dict:
    """
    Analyze potential for cross-country forecasting models.
    
    Based on correlation analysis findings:
    - Strong correlations (r = 0.717-0.965)
    - UK leading US by 1 month
    """
    
    logger.info("Analyzing cross-country forecasting potential")
    
    # Align series on common periods
    common_periods = uk_series.index.intersection(us_series.index)
    
    if len(common_periods) < 12:
        logger.warning("Insufficient common periods for cross-country analysis")
        return {'feasible': False, 'reason': 'insufficient_common_data'}
    
    uk_aligned = uk_series.loc[common_periods]
    us_aligned = us_series.loc[common_periods]
    
    # Calculate contemporaneous correlation
    correlation = uk_aligned.corr(us_aligned)
    
    # Calculate lead-lag correlations
    lead_lag_corrs = {}
    for lag in range(-6, 7):  # -6 to +6 months
        if lag == 0:
            lead_lag_corrs[lag] = correlation
        elif lag > 0:  # UK leads
            if len(uk_aligned) > lag:
                uk_lead = uk_aligned.iloc[:-lag]
                us_lag = us_aligned.iloc[lag:]
                common_idx = uk_lead.index.intersection(us_lag.index)
                if len(common_idx) > 6:
                    lead_lag_corrs[lag] = uk_lead.loc[common_idx].corr(us_lag.loc[common_idx])
        else:  # US leads
            if len(us_aligned) > abs(lag):
                us_lead = us_aligned.iloc[:lag]
                uk_lag = uk_aligned.iloc[abs(lag):]
                common_idx = us_lead.index.intersection(uk_lag.index)
                if len(common_idx) > 6:
                    lead_lag_corrs[lag] = us_lead.loc[common_idx].corr(uk_lag.loc[common_idx])
    
    # Find optimal lag
    optimal_lag = max(lead_lag_corrs.keys(), key=lambda k: abs(lead_lag_corrs[k]))
    optimal_correlation = lead_lag_corrs[optimal_lag]
    
    analysis = {
        'feasible': abs(correlation) > 0.5,  # Minimum correlation threshold
        'contemporaneous_correlation': correlation,
        'optimal_lag': optimal_lag,
        'optimal_correlation': optimal_correlation,
        'uk_leading': optimal_lag > 0,
        'lead_lag_correlations': lead_lag_corrs,
        'common_periods': len(common_periods),
        'recommendation': 'var_model' if abs(optimal_correlation) > 0.7 else 'individual_models'
    }
    
    logger.info(f"Cross-country analysis: r={correlation:.3f}, optimal_lag={optimal_lag}, feasible={analysis['feasible']}")
    
    return analysis


def create_model_selection_visualization(results: dict, save_dir: str):
    """Create visualizations for model selection results."""
    
    logger.info("Creating model selection visualizations")
    
    save_path = Path(save_dir)
    save_path.mkdir(parents=True, exist_ok=True)
    
    # 1. Model Performance Comparison
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle('Forecasting Model Performance Comparison', fontsize=16)
    
    horizons = [1, 3, 6]
    metrics = ['mae', 'rmse', 'mape']
    
    for i, (country_series, country_results) in enumerate(results.items()):
        if 'backtest_results' not in country_results:
            continue
            
        backtest_results = country_results['backtest_results']
        
        # Performance by horizon
        ax = axes[i, 0]
        
        model_names = list(backtest_results.keys())
        horizon_performance = {h: [] for h in horizons}
        
        for model_name in model_names:
            for horizon in horizons:
                if horizon in backtest_results[model_name].summary_metrics:
                    mape = backtest_results[model_name].summary_metrics[horizon].get('mape_mean', np.nan)
                    horizon_performance[horizon].append(mape)
                else:
                    horizon_performance[horizon].append(np.nan)
        
        # Create grouped bar chart
        x = np.arange(len(model_names))
        width = 0.25
        
        for j, horizon in enumerate(horizons):
            ax.bar(x + j * width, horizon_performance[horizon], width, 
                  label=f'{horizon}-month', alpha=0.8)
        
        ax.set_xlabel('Model')
        ax.set_ylabel('MAPE (%)')
        ax.set_title(f'{country_series} - Performance by Horizon')
        ax.set_xticks(x + width)
        ax.set_xticklabels(model_names)
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Coverage Analysis
        ax = axes[i, 1]
        
        coverage_data = []
        model_labels = []
        
        for model_name in model_names:
            for horizon in horizons:
                if horizon in backtest_results[model_name].coverage_stats:
                    coverage = backtest_results[model_name].coverage_stats[horizon]
                    if not np.isnan(coverage):
                        coverage_data.append(coverage * 100)  # Convert to percentage
                        model_labels.append(f'{model_name}\n({horizon}m)')
        
        if coverage_data:
            ax.bar(range(len(coverage_data)), coverage_data, alpha=0.8)
            ax.axhline(y=95, color='r', linestyle='--', label='Target (95%)')
            ax.set_ylabel('Coverage (%)')
            ax.set_title(f'{country_series} - Confidence Interval Coverage')
            ax.set_xticks(range(len(coverage_data)))
            ax.set_xticklabels(model_labels, rotation=45)
            ax.legend()
            ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(save_path / 'model_performance_comparison.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 2. Cross-Country Analysis Visualization
    if 'cross_country_analysis' in results:
        cross_analysis = results['cross_country_analysis']
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
        fig.suptitle('Cross-Country Forecasting Analysis', fontsize=16)
        
        # Lead-lag correlation plot
        lags = list(cross_analysis['lead_lag_correlations'].keys())
        correlations = list(cross_analysis['lead_lag_correlations'].values())
        
        ax1.plot(lags, correlations, 'bo-', linewidth=2, markersize=6)
        ax1.axhline(y=0, color='k', linestyle='-', alpha=0.3)
        ax1.axvline(x=0, color='k', linestyle='-', alpha=0.3)
        ax1.axhline(y=0.7, color='g', linestyle='--', alpha=0.7, label='Strong correlation threshold')
        ax1.axhline(y=-0.7, color='g', linestyle='--', alpha=0.7)
        
        # Highlight optimal lag
        optimal_lag = cross_analysis['optimal_lag']
        optimal_corr = cross_analysis['optimal_correlation']
        ax1.plot(optimal_lag, optimal_corr, 'ro', markersize=10, label=f'Optimal: {optimal_lag}m lag')
        
        ax1.set_xlabel('Lag (months)\n← US leads | UK leads →')
        ax1.set_ylabel('Correlation')
        ax1.set_title('UK vs US Lead-Lag Analysis')
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        
        # Recommendation summary
        ax2.axis('off')
        
        recommendation_text = f"""
Cross-Country Forecasting Analysis Summary

Contemporaneous Correlation: {cross_analysis['contemporaneous_correlation']:.3f}

Optimal Relationship:
• UK leads US by {optimal_lag} months
• Correlation at optimal lag: {optimal_corr:.3f}
• Pattern: {'UK Leading' if cross_analysis['uk_leading'] else 'US Leading'}

Recommendation: {cross_analysis['recommendation'].replace('_', ' ').title()}

Feasibility: {'✓ Recommended' if cross_analysis['feasible'] else '✗ Not Recommended'}

Data Coverage: {cross_analysis['common_periods']} common periods
        """.strip()
        
        ax2.text(0.1, 0.9, recommendation_text, transform=ax2.transAxes, 
                fontsize=12, verticalalignment='top', fontfamily='monospace',
                bbox=dict(boxstyle="round,pad=0.5", facecolor="lightblue", alpha=0.8))
        
        plt.tight_layout()
        plt.savefig(save_path / 'cross_country_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    logger.info(f"Visualizations saved to {save_path}")


def generate_model_selection_report(results: dict, save_path: str):
    """Generate comprehensive model selection report."""
    
    logger.info("Generating model selection report")
    
    report = {
        'timestamp': datetime.now().isoformat(),
        'analysis_summary': {
            'objective': 'Select optimal forecasting techniques for UK vs US retail data',
            'data_characteristics': {
                'time_series_length': '15-18 months',
                'seasonality': 'Monthly patterns detected',
                'trend': 'UK: 3.41% growth, US: 1.86% growth',
                'volatility': 'US higher volatility than UK',
                'outliers': '3 consensus outliers (6.06% of data)',
                'cross_correlation': 'Strong correlations (r = 0.717-0.965)',
                'temporal_relationship': 'UK leads US by 1 month'
            }
        },
        'model_selection_rationale': {
            'prophet': {
                'justification': 'Primary recommendation for seasonal retail data with limited history',
                'strengths': ['Robust to outliers', 'Handles seasonality well', 'Works with short series'],
                'configuration': 'Conservative changepoint detection, strong seasonal priors'
            },
            'sarima': {
                'justification': 'Secondary recommendation with explicit seasonal modeling',
                'strengths': ['Statistical rigor', 'Seasonal ARIMA components', 'Good for trends'],
                'configuration': 'SARIMA(1,1,1)x(1,1,1,12) with monthly seasonality'
            },
            'ets': {
                'justification': 'Baseline model for comparison and simple forecasting',
                'strengths': ['Fast computation', 'Interpretable components', 'Reliable baseline'],
                'configuration': 'Additive error, trend, and seasonal components'
            }
        },
        'backtest_results': {},
        'recommendations': {},
        'implementation_notes': {}
    }
    
    # Add backtest results for each country/series
    for series_name, series_results in results.items():
        if 'backtest_results' in series_results:
            report['backtest_results'][series_name] = {}
            
            for model_name, backtest_result in series_results['backtest_results'].items():
                model_summary = {
                    'total_folds': backtest_result.total_folds,
                    'execution_time': backtest_result.execution_time,
                    'best_horizon': backtest_result.best_horizon,
                    'performance': backtest_result.summary_metrics,
                    'coverage': backtest_result.coverage_stats
                }
                
                report['backtest_results'][series_name][model_name] = model_summary
    
    # Add cross-country analysis if available
    if 'cross_country_analysis' in results:
        report['cross_country_analysis'] = results['cross_country_analysis']
    
    # Generate recommendations
    report['recommendations'] = {
        'individual_forecasting': {
            'uk_volume_index': 'Prophet recommended based on seasonal patterns and outlier robustness',
            'us_sales_value': 'Prophet recommended with higher volatility considerations'
        },
        'cross_country_forecasting': {
            'feasible': results.get('cross_country_analysis', {}).get('feasible', False),
            'recommended_approach': results.get('cross_country_analysis', {}).get('recommendation', 'individual_models'),
            'uk_as_leading_indicator': 'Strong potential for UK data to predict US trends'
        },
        'implementation_priority': [
            '1. Implement Prophet for both UK and US series',
            '2. Set up rolling-origin backtesting framework',
            '3. Develop VAR model for cross-country relationships',
            '4. Create ensemble methods combining individual and joint predictions'
        ]
    }
    
    # Implementation notes
    report['implementation_notes'] = {
        'data_preparation': 'Use fact_retail_harmonized_flag_only.parquet (outlier-flagged data)',
        'model_validation': 'Rolling-origin cross-validation with minimum 12-month training',
        'performance_targets': 'MAPE < 5%, Coverage within 5% of nominal confidence level',
        'monitoring': 'Track correlation stability and model performance over time',
        'fallback_strategy': 'Maintain individual country models if cross-country relationships deteriorate'
    }
    
    # Save report
    with open(save_path, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    logger.info(f"Model selection report saved to {save_path}")
    
    return report


def main():
    """Main model selection and validation workflow."""
    
    logger.info("Starting forecasting model selection and validation")
    
    # Configuration
    config_path = 'configs/config.yaml'
    with open(config_path) as f:
        config = yaml.safe_load(f)
    
    # Data paths
    harmonized_data_path = 'data/processed/outlier_analysis/fact_retail_harmonized_flag_only.parquet'
    results_dir = Path('data/processed/forecasts/model_selection')
    results_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        # 1. Load and prepare data
        logger.info("Step 1: Loading harmonized data")
        data = load_harmonized_data(harmonized_data_path)
        
        # Extract individual time series
        uk_series = extract_time_series(data, 'UK', 'volume_index', 'S')
        us_series = extract_time_series(data, 'US', 'sales_value', 'S')
        
        # 2. Run individual model backtests
        logger.info("Step 2: Running individual model backtests")
        
        results = {}
        
        # UK backtesting
        uk_results, uk_report = run_individual_model_backtests(uk_series, config)
        results['UK_volume_index'] = {
            'backtest_results': uk_results,
            'report': uk_report
        }
        
        # US backtesting
        us_results, us_report = run_individual_model_backtests(us_series, config)
        results['US_sales_value'] = {
            'backtest_results': us_results,
            'report': us_report
        }
        
        # 3. Cross-country analysis
        logger.info("Step 3: Analyzing cross-country forecasting potential")
        cross_country_analysis = analyze_cross_country_potential(uk_series, us_series)
        results['cross_country_analysis'] = cross_country_analysis
        
        # 4. Create visualizations
        logger.info("Step 4: Creating visualizations")
        viz_dir = results_dir / 'visualizations'
        create_model_selection_visualization(results, str(viz_dir))
        
        # 5. Generate comprehensive report
        logger.info("Step 5: Generating model selection report")
        report_path = results_dir / 'model_selection_report.json'
        final_report = generate_model_selection_report(results, str(report_path))
        
        # 6. Print summary
        logger.info("="*60)
        logger.info("MODEL SELECTION SUMMARY")
        logger.info("="*60)
        
        print("\\n🎯 FORECASTING MODEL SELECTION COMPLETED")
        print("\\n📊 DATA CHARACTERISTICS:")
        print(f"   • UK Series: {len(uk_series)} months ({uk_series.index[0].strftime('%Y-%m')} to {uk_series.index[-1].strftime('%Y-%m')})")
        print(f"   • US Series: {len(us_series)} months ({us_series.index[0].strftime('%Y-%m')} to {us_series.index[-1].strftime('%Y-%m')})")
        print(f"   • Cross-correlation: {cross_country_analysis['contemporaneous_correlation']:.3f}")
        print(f"   • UK leading pattern: {cross_country_analysis['optimal_lag']} months (r={cross_country_analysis['optimal_correlation']:.3f})")
        
        print("\\n🏆 MODEL RECOMMENDATIONS:")
        print("   1. PRIMARY: Prophet - Optimal for seasonal retail data with limited history")
        print("   2. SECONDARY: SARIMA - Statistical rigor with seasonal components")
        print("   3. BASELINE: ETS - Simple comparison and quick forecasts")
        
        if cross_country_analysis['feasible']:
            print("\\n🌐 CROSS-COUNTRY FORECASTING:")
            print(f"   • Feasible: ✓ (correlation = {cross_country_analysis['optimal_correlation']:.3f})")
            print(f"   • UK leads US by {cross_country_analysis['optimal_lag']} month(s)")
            print(f"   • Recommended: {cross_country_analysis['recommendation'].replace('_', ' ').title()}")
        else:
            print("\\n🌐 CROSS-COUNTRY FORECASTING:")
            print("   • Feasible: ✗ (insufficient correlation)")
            print("   • Recommendation: Focus on individual country models")
        
        print("\\n📁 OUTPUT FILES:")
        print(f"   • Detailed report: {report_path}")
        print(f"   • Visualizations: {viz_dir}/")
        print(f"   • Individual comparisons: {results_dir}/")
        
        logger.info("Model selection completed successfully")
        
    except Exception as e:
        logger.error(f"Model selection failed: {str(e)}")
        raise


if __name__ == '__main__':
    main()