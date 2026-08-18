#!/usr/bin/env python3
"""
Model Training and Evaluation with Time-Series Aware Data Splitting

This script implements the complete model training and evaluation pipeline
using time-series aware data splitting methods. It demonstrates:

1. Data loading and validation
2. Time-series aware train/test splitting  
3. Model training on multiple splits
4. Performance evaluation with proper metrics
5. Cross-validation results aggregation
6. Model comparison and selection

Based on retail data characteristics and splitting best practices.

Author: AI Business Intelligence Assistant
Date: 2025-08-11
"""

import sys
import os
from pathlib import Path
import pandas as pd
import numpy as np
import json
import yaml
from datetime import datetime
import logging
from typing import Dict, List, Optional, Tuple

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from analysis_toolkit.forecast.data_split import (
    SplitConfig, SplitterFactory, create_multi_series_splits, 
    analyze_split_characteristics
)
from analysis_toolkit.forecast.models import ForecastModelFactory, calculate_forecast_metrics
from analysis_toolkit.forecast.backtest import TimeSeriesBacktester, BacktestConfig, ModelComparison

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/model_training.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_retail_data_for_training() -> Dict[str, pd.Series]:
    """Load and prepare retail data for model training."""
    
    logger.info("Loading retail data for model training")
    
    # Try to load real harmonized data
    data_paths = [
        'data/processed/outlier_analysis/fact_retail_harmonized_flag_only.parquet',
        'data/processed/harmonized/fact_retail_harmonized.parquet'
    ]
    
    for data_path in data_paths:
        if Path(data_path).exists():
            logger.info(f"Loading data from {data_path}")
            
            data = pd.read_parquet(data_path)
            data['period'] = pd.to_datetime(data['period'])
            
            # Extract series
            series_dict = {}
            
            # UK volume index
            uk_mask = (
                (data['country'] == 'UK') & 
                (data['series_kind'] == 'volume_index') & 
                (data['sa_flag'] == 'S')
            )
            if uk_mask.any():
                uk_series = data[uk_mask].set_index('period')['value_native'].sort_index()
                uk_series.name = 'UK_volume_index'
                series_dict['UK_volume_index'] = uk_series
            
            # US sales value  
            us_mask = (
                (data['country'] == 'US') & 
                (data['series_kind'] == 'sales_value') & 
                (data['sa_flag'] == 'S')
            )
            if us_mask.any():
                us_series = data[us_mask].set_index('period')['value_native'].sort_index()
                us_series.name = 'US_sales_value'
                series_dict['US_sales_value'] = us_series
            
            if series_dict:
                logger.info(f"Successfully loaded {len(series_dict)} series")
                for name, series in series_dict.items():
                    logger.info(f"  {name}: {len(series)} periods ({series.index[0].strftime('%Y-%m')} to {series.index[-1].strftime('%Y-%m')})")
                return series_dict
    
    logger.warning("Real data not found, creating synthetic data for demonstration")
    return create_synthetic_training_data()


def create_synthetic_training_data() -> Dict[str, pd.Series]:
    """Create synthetic data optimized for training demonstration."""
    
    # Create 30 months of data (enough for robust splitting)
    start_date = '2021-01-01'
    periods = 30
    dates = pd.date_range(start=start_date, periods=periods, freq='MS')
    
    np.random.seed(42)  # Reproducible results
    
    # UK volume index with realistic characteristics
    uk_base = 118
    uk_trend = np.linspace(0, uk_base * 0.05, periods)  # 5% growth over period
    uk_seasonal = uk_base * 0.02 * np.sin(2 * np.pi * np.arange(periods) / 12)
    uk_noise = np.random.normal(0, uk_base * 0.008, periods)
    
    # Add some realistic events (outliers as found in EDA)
    uk_events = np.zeros(periods)
    uk_events[8] = -uk_base * 0.02  # Small dip
    uk_events[18] = uk_base * 0.025  # Recovery spike
    
    uk_values = uk_base + uk_trend + uk_seasonal + uk_noise + uk_events
    uk_series = pd.Series(uk_values, index=dates, name='UK_volume_index')
    
    # US sales value correlated with UK (1-month lag as found in analysis)
    us_base = 670000
    us_trend = np.linspace(0, us_base * 0.04, periods)  # 4% growth
    us_seasonal = us_base * 0.018 * np.sin(2 * np.pi * np.arange(periods) / 12 + 0.3)
    
    # UK influence with lag
    uk_influence = np.zeros(periods)
    for i in range(1, periods):
        uk_normalized = (uk_values[i-1] - uk_base) / uk_base
        uk_influence[i] = us_base * 0.015 * uk_normalized
    
    us_noise = np.random.normal(0, us_base * 0.012, periods)
    us_values = us_base + us_trend + us_seasonal + uk_influence + us_noise
    us_series = pd.Series(us_values, index=dates, name='US_sales_value')
    
    logger.info("Created synthetic training data with UK-US correlation")
    
    return {
        'UK_volume_index': uk_series,
        'US_sales_value': us_series
    }


def demonstrate_splitting_strategies(series: pd.Series, series_name: str) -> Dict:
    """Demonstrate different splitting strategies for model training."""
    
    logger.info(f"Demonstrating splitting strategies for {series_name}")
    
    results = {}
    
    # 1. Simple train/validation/test split
    simple_config = SplitConfig(
        test_size=6,  # 6 months test
        gap=1  # 1 month gap to simulate forecasting reality
    )
    
    simple_splitter = SplitterFactory.create_splitter('simple', simple_config)
    simple_splits = simple_splitter.split(series)
    
    results['simple'] = {
        'splits': simple_splits,
        'description': 'Single train/test split for final evaluation',
        'use_case': 'Final model performance assessment'
    }
    
    # 2. Rolling-origin cross-validation
    rolling_config = SplitConfig(
        test_size=3,  # 3-month test windows
        min_train_size=12,  # At least 1 year of training
        step_size=2,  # Move window by 2 months
        gap=1,  # 1 month gap
        max_splits=6  # Limit number of splits
    )
    
    rolling_splitter = SplitterFactory.create_splitter('rolling_origin', rolling_config)
    rolling_splits = rolling_splitter.split(series)
    
    results['rolling_origin'] = {
        'splits': rolling_splits,
        'description': 'Multiple expanding-window splits',
        'use_case': 'Model selection and hyperparameter tuning'
    }
    
    # 3. Walk-forward optimization (if data is long enough)
    if len(series) >= 20:
        walk_config = SplitConfig(
            train_size=15,  # Fixed 15-month training window
            test_size=2,    # 2-month test
            step_size=3,    # Move by 3 months
            gap=0,          # No gap for walk-forward
            max_splits=4
        )
        
        walk_splitter = SplitterFactory.create_splitter('walk_forward', walk_config)
        walk_splits = walk_splitter.split(series)
        
        results['walk_forward'] = {
            'splits': walk_splits,
            'description': 'Fixed-window sliding splits',
            'use_case': 'Production model retraining simulation'
        }
    
    # 4. Seasonal-aware splitting (if data has multiple seasons)
    if len(series) >= 24:
        seasonal_config = SplitConfig(
            test_size=6,
            min_train_size=18,  # 1.5 seasons minimum
            gap=0,
            max_splits=3
        )
        
        seasonal_splitter = SplitterFactory.create_splitter(
            'seasonal', 
            seasonal_config, 
            seasonal_period=12
        )
        seasonal_splits = seasonal_splitter.split(series)
        
        results['seasonal'] = {
            'splits': seasonal_splits,
            'description': 'Season-aligned splits',
            'use_case': 'Seasonal model validation'
        }
    
    # Analysis
    logger.info(f"Created {len(results)} splitting strategies for {series_name}")
    for strategy, data in results.items():
        n_splits = len(data['splits'])
        logger.info(f"  {strategy}: {n_splits} splits")
    
    return results


def train_model_on_splits(
    splits: List,
    model_type: str,
    model_config: Dict,
    series_name: str
) -> Dict:
    """Train and evaluate a model across multiple splits."""
    
    logger.info(f"Training {model_type} model on {len(splits)} splits for {series_name}")
    
    results = {
        'model_type': model_type,
        'series_name': series_name,
        'split_results': [],
        'aggregated_metrics': {},
        'training_time': 0
    }
    
    start_time = datetime.now()
    all_metrics = []
    
    for i, split in enumerate(splits):
        try:
            # Create and train model
            model = ForecastModelFactory.create_model(model_type, model_config)
            model.fit(split.train_data)
            
            # Generate forecast
            test_size = len(split.test_data)
            forecast_result = model.predict(horizon=test_size, alpha=0.05)
            
            # Calculate metrics
            actual_values = split.test_data.values
            predicted_values = forecast_result.forecast[:len(actual_values)]
            
            metrics = calculate_forecast_metrics(actual_values, predicted_values)
            
            # Calculate coverage
            lower_ci = forecast_result.lower_ci[:len(actual_values)]
            upper_ci = forecast_result.upper_ci[:len(actual_values)]
            within_ci = np.logical_and(actual_values >= lower_ci, actual_values <= upper_ci)
            coverage = np.mean(within_ci) if len(within_ci) > 0 else np.nan
            
            split_result = {
                'split_id': split.split_id,
                'train_size': len(split.train_data),
                'test_size': len(split.test_data),
                'train_period': f"{split.train_start.strftime('%Y-%m')} to {split.train_end.strftime('%Y-%m')}",
                'test_period': f"{split.test_start.strftime('%Y-%m')} to {split.test_end.strftime('%Y-%m')}",
                'metrics': metrics,
                'coverage': coverage
            }
            
            results['split_results'].append(split_result)
            all_metrics.append(metrics)
            
            logger.info(f"  Split {i}: MAE={metrics['mae']:.2f}, MAPE={metrics['mape']:.1f}%, Coverage={coverage:.1%}")
            
        except Exception as e:
            logger.error(f"  Split {i} failed: {str(e)}")
            continue
    
    # Aggregate metrics across splits
    if all_metrics:
        for metric in ['mae', 'rmse', 'mape']:
            values = [m[metric] for m in all_metrics if not np.isnan(m[metric])]
            if values:
                results['aggregated_metrics'][metric] = {
                    'mean': np.mean(values),
                    'std': np.std(values),
                    'median': np.median(values),
                    'min': np.min(values),
                    'max': np.max(values)
                }
    
    results['training_time'] = (datetime.now() - start_time).total_seconds()
    
    logger.info(f"Model training completed in {results['training_time']:.1f} seconds")
    if results['aggregated_metrics']:
        mape_stats = results['aggregated_metrics'].get('mape', {})
        logger.info(f"MAPE: {mape_stats.get('mean', 0):.1f}% ± {mape_stats.get('std', 0):.1f}%")
    
    return results


def compare_models_across_strategies(
    series_dict: Dict[str, pd.Series],
    model_configs: Dict[str, Dict]
) -> Dict:
    """Compare different models across splitting strategies."""
    
    logger.info("Comparing models across splitting strategies")
    
    comparison_results = {}
    
    for series_name, series in series_dict.items():
        logger.info(f"\\nProcessing {series_name}")
        
        # Get splitting strategies
        splitting_results = demonstrate_splitting_strategies(series, series_name)
        
        series_results = {
            'series_info': {
                'name': series_name,
                'length': len(series),
                'date_range': f"{series.index[0].strftime('%Y-%m')} to {series.index[-1].strftime('%Y-%m')}"
            },
            'splitting_strategies': {},
            'model_comparisons': {}
        }
        
        # For each splitting strategy, test all models
        for strategy_name, strategy_data in splitting_results.items():
            splits = strategy_data['splits']
            
            logger.info(f"  Testing {strategy_name} strategy ({len(splits)} splits)")
            
            strategy_results = {
                'description': strategy_data['description'],
                'use_case': strategy_data['use_case'],
                'n_splits': len(splits),
                'model_results': {}
            }
            
            # Test each model type
            for model_name, model_config in model_configs.items():
                logger.info(f"    Training {model_name}")
                
                model_results = train_model_on_splits(
                    splits, model_name, model_config, series_name
                )
                
                strategy_results['model_results'][model_name] = model_results
            
            series_results['splitting_strategies'][strategy_name] = strategy_results
        
        comparison_results[series_name] = series_results
    
    return comparison_results


def generate_training_recommendations(comparison_results: Dict) -> List[Dict]:
    """Generate recommendations based on training results."""
    
    logger.info("Generating training recommendations")
    
    recommendations = []
    
    for series_name, series_results in comparison_results.items():
        
        # Find best model for each use case
        best_models = {}
        
        for strategy_name, strategy_data in series_results['splitting_strategies'].items():
            use_case = strategy_data['use_case']
            
            # Compare models by mean MAPE
            model_scores = {}
            for model_name, model_results in strategy_data['model_results'].items():
                if model_results['aggregated_metrics']:
                    mape_mean = model_results['aggregated_metrics'].get('mape', {}).get('mean', float('inf'))
                    model_scores[model_name] = mape_mean
            
            if model_scores:
                best_model = min(model_scores.keys(), key=lambda k: model_scores[k])
                best_score = model_scores[best_model]
                
                best_models[use_case] = {
                    'model': best_model,
                    'strategy': strategy_name,
                    'mape': best_score
                }
        
        # Create recommendations
        for use_case, best_info in best_models.items():
            recommendation = {
                'series': series_name,
                'use_case': use_case,
                'recommended_model': best_info['model'],
                'splitting_strategy': best_info['strategy'],
                'expected_mape': best_info['mape'],
                'confidence': 'High' if best_info['mape'] < 5 else 'Medium' if best_info['mape'] < 10 else 'Low'
            }
            recommendations.append(recommendation)
    
    return recommendations


def create_training_visualizations(comparison_results: Dict, save_dir: str):
    """Create visualizations of training results."""
    
    logger.info("Creating training result visualizations")
    
    try:
        import matplotlib.pyplot as plt
        import seaborn as sns
        
        save_path = Path(save_dir)
        save_path.mkdir(parents=True, exist_ok=True)
        
        # Model performance comparison
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Model Training Results Comparison', fontsize=16)
        
        for idx, (series_name, series_results) in enumerate(comparison_results.items()):
            if idx >= 2:
                break
                
            # MAPE comparison across strategies and models
            ax = axes[idx, 0]
            
            strategies = list(series_results['splitting_strategies'].keys())
            models = list(series_results['splitting_strategies'][strategies[0]]['model_results'].keys())
            
            mape_data = []
            for strategy in strategies:
                for model in models:
                    model_results = series_results['splitting_strategies'][strategy]['model_results'][model]
                    if model_results['aggregated_metrics']:
                        mape = model_results['aggregated_metrics'].get('mape', {}).get('mean', np.nan)
                        if not np.isnan(mape):
                            mape_data.append({
                                'Strategy': strategy,
                                'Model': model,
                                'MAPE': mape
                            })
            
            if mape_data:
                mape_df = pd.DataFrame(mape_data)
                mape_pivot = mape_df.pivot(index='Strategy', columns='Model', values='MAPE')
                sns.heatmap(mape_pivot, annot=True, fmt='.1f', cmap='RdYlGn_r', ax=ax)
                ax.set_title(f'{series_name} - MAPE Comparison')
            
            # Training time comparison
            ax = axes[idx, 1]
            
            time_data = []
            for strategy in strategies:
                for model in models:
                    model_results = series_results['splitting_strategies'][strategy]['model_results'][model]
                    time_data.append({
                        'Strategy': strategy,
                        'Model': model,
                        'Time': model_results['training_time']
                    })
            
            if time_data:
                time_df = pd.DataFrame(time_data)
                time_pivot = time_df.pivot(index='Strategy', columns='Model', values='Time')
                sns.heatmap(time_pivot, annot=True, fmt='.1f', cmap='Blues', ax=ax)
                ax.set_title(f'{series_name} - Training Time (seconds)')
        
        plt.tight_layout()
        plt.savefig(save_path / 'model_training_comparison.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Training visualizations saved to {save_path}")
        
    except ImportError:
        logger.warning("Matplotlib/seaborn not available, skipping visualizations")
    except Exception as e:
        logger.error(f"Visualization creation failed: {str(e)}")


def save_training_results(comparison_results: Dict, recommendations: List, save_dir: str):
    """Save comprehensive training results."""
    
    save_path = Path(save_dir)
    save_path.mkdir(parents=True, exist_ok=True)
    
    # Main results report
    report = {
        'timestamp': datetime.now().isoformat(),
        'summary': {
            'series_analyzed': len(comparison_results),
            'models_tested': len(set(
                model_name
                for series_results in comparison_results.values()
                for strategy_data in series_results['splitting_strategies'].values()
                for model_name in strategy_data['model_results'].keys()
            )),
            'strategies_used': len(set(
                strategy_name
                for series_results in comparison_results.values()
                for strategy_name in series_results['splitting_strategies'].keys()
            ))
        },
        'detailed_results': comparison_results,
        'recommendations': recommendations
    }
    
    # Save main report
    with open(save_path / 'model_training_results.json', 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    # Save recommendations separately
    with open(save_path / 'training_recommendations.json', 'w') as f:
        json.dump(recommendations, f, indent=2, default=str)
    
    # Create summary CSV for easy analysis
    summary_data = []
    for series_name, series_results in comparison_results.items():
        for strategy_name, strategy_data in series_results['splitting_strategies'].items():
            for model_name, model_results in strategy_data['model_results'].items():
                if model_results['aggregated_metrics']:
                    row = {
                        'Series': series_name,
                        'Strategy': strategy_name,
                        'Model': model_name,
                        'N_Splits': len(model_results['split_results']),
                        'MAPE_Mean': model_results['aggregated_metrics'].get('mape', {}).get('mean', np.nan),
                        'MAPE_Std': model_results['aggregated_metrics'].get('mape', {}).get('std', np.nan),
                        'MAE_Mean': model_results['aggregated_metrics'].get('mae', {}).get('mean', np.nan),
                        'RMSE_Mean': model_results['aggregated_metrics'].get('rmse', {}).get('mean', np.nan),
                        'Training_Time': model_results['training_time']
                    }
                    summary_data.append(row)
    
    if summary_data:
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_csv(save_path / 'training_summary.csv', index=False)
    
    logger.info(f"Training results saved to {save_path}")


def main():
    """Run the complete model training and evaluation pipeline."""
    
    print("🚂 MODEL TRAINING WITH TIME-SERIES AWARE DATA SPLITTING")
    print("=" * 70)
    print("This script demonstrates complete model training pipeline using")
    print("various time-series aware data splitting strategies.")
    
    # Set up results directory
    results_dir = Path('data/processed/forecasts/model_training')
    results_dir.mkdir(parents=True, exist_ok=True)
    
    # Ensure logs directory exists
    Path('logs').mkdir(exist_ok=True)
    
    try:
        # 1. Load configuration
        logger.info("Loading configuration")
        config_path = 'configs/config.yaml'
        if Path(config_path).exists():
            with open(config_path) as f:
                config = yaml.safe_load(f)
        else:
            logger.warning("Config file not found, using defaults")
            config = {}
        
        # 2. Load data
        logger.info("\\nSTEP 1: Loading retail data")
        series_dict = load_retail_data_for_training()
        
        # 3. Define models to test
        logger.info("\\nSTEP 2: Defining models to test")
        
        # Note: We'll create simplified configs that work without external dependencies
        model_configs = {
            'ets': {
                'ets': {
                    'error': 'add',
                    'trend': 'add', 
                    'seasonal': 'add',
                    'seasonal_periods': 12
                }
            }
        }
        
        # Add Prophet and SARIMA if config available
        if config.get('forecasting', {}).get('models', {}).get('enabled'):
            enabled_models = config['forecasting']['models']['enabled']
            if 'prophet' in enabled_models:
                model_configs['prophet'] = config['forecasting']['models'].get('prophet', {})
            if 'arima' in enabled_models:
                model_configs['sarima'] = config['forecasting']['models'].get('arima', {})
        
        logger.info(f"Testing models: {list(model_configs.keys())}")
        
        # 4. Run training comparison
        logger.info("\\nSTEP 3: Running model training comparison")
        comparison_results = compare_models_across_strategies(series_dict, model_configs)
        
        # 5. Generate recommendations
        logger.info("\\nSTEP 4: Generating recommendations")
        recommendations = generate_training_recommendations(comparison_results)
        
        # 6. Create visualizations
        logger.info("\\nSTEP 5: Creating visualizations")
        viz_dir = results_dir / 'visualizations'
        create_training_visualizations(comparison_results, str(viz_dir))
        
        # 7. Save results
        logger.info("\\nSTEP 6: Saving results")
        save_training_results(comparison_results, recommendations, str(results_dir))
        
        # 8. Display summary
        print("\\n" + "=" * 70)
        print("📋 TRAINING SUMMARY")
        print("=" * 70)
        
        total_models = len(model_configs)
        total_series = len(series_dict)
        total_strategies = len(set(
            strategy_name
            for series_results in comparison_results.values()
            for strategy_name in series_results['splitting_strategies'].keys()
        ))
        
        print(f"\\n✅ Training completed successfully!")
        print(f"   • Series analyzed: {total_series}")
        print(f"   • Models tested: {total_models}")
        print(f"   • Splitting strategies: {total_strategies}")
        print(f"   • Total experiments: {total_models * total_series * total_strategies}")
        
        if recommendations:
            print(f"\\n🎯 Top Recommendations:")
            for i, rec in enumerate(recommendations[:3], 1):
                confidence_emoji = "🟢" if rec['confidence'] == 'High' else "🟡" if rec['confidence'] == 'Medium' else "🔴"
                print(f"   {i}. {rec['series']} - {rec['use_case']}")
                print(f"      Model: {rec['recommended_model']} | Strategy: {rec['splitting_strategy']} | MAPE: {rec['expected_mape']:.1f}% {confidence_emoji}")
        
        print(f"\\n📁 Results saved to:")
        print(f"   • Detailed results: {results_dir}/model_training_results.json")
        print(f"   • Recommendations: {results_dir}/training_recommendations.json")
        print(f"   • Summary CSV: {results_dir}/training_summary.csv")
        print(f"   • Visualizations: {viz_dir}/")
        
        print(f"\\n📝 Next Steps:")
        print(f"1. Review recommendations and select best models")
        print(f"2. Implement production training pipeline using recommended strategies")
        print(f"3. Set up model monitoring and retraining schedules")
        print(f"4. Deploy selected models for real-time forecasting")
        
        return True
        
    except Exception as e:
        logger.error(f"Training pipeline failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)