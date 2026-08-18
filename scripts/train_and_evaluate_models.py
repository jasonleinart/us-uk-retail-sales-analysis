#!/usr/bin/env python3
"""
Train and Evaluate Forecasting Models

This script implements actual model training and evaluation using the
time-series aware splitting framework and forecasting models we've built.

It performs:
1. Data loading and preparation
2. Model training using proper time-series splits
3. Performance evaluation with MAE, RMSE, MAPE metrics
4. Cross-validation and model comparison
5. Results documentation and visualization

Based on our data-driven model selection and splitting strategies.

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
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Optional, Tuple, Any
import warnings
warnings.filterwarnings('ignore')

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from analysis_toolkit.forecast.data_split import SplitConfig, SplitterFactory, analyze_split_characteristics
from analysis_toolkit.forecast.models import calculate_forecast_metrics
from analysis_toolkit.forecast.backtest import TimeSeriesBacktester, BacktestConfig, ModelComparison

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/model_training.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ModelTrainer:
    """Handles training and evaluation of forecasting models."""
    
    def __init__(self, config: Dict):
        self.config = config
        self.results = {}
        
    def load_retail_data(self) -> Dict[str, pd.Series]:
        """Load retail data for training."""
        logger.info("Loading retail data for model training")
        
        # Try loading harmonized data
        data_paths = [
            'data/processed/outlier_analysis/fact_retail_harmonized_flag_only.parquet',
            'data/processed/harmonized/fact_retail_harmonized.parquet'
        ]
        
        for data_path in data_paths:
            if Path(data_path).exists():
                logger.info(f"Loading data from {data_path}")
                data = pd.read_parquet(data_path)
                data['period'] = pd.to_datetime(data['period'])
                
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
                    for name, series in series_dict.items():
                        logger.info(f"  {name}: {len(series)} periods ({series.index[0].strftime('%Y-%m')} to {series.index[-1].strftime('%Y-%m')})")
                    return series_dict
        
        # Fallback to synthetic data
        logger.warning("Real data not found, creating synthetic data")
        return self._create_synthetic_data()
    
    def _create_synthetic_data(self) -> Dict[str, pd.Series]:
        """Create synthetic data based on our EDA findings."""
        np.random.seed(42)
        
        # Create 24 months of data (enough for robust training)
        periods = 24
        dates = pd.date_range('2022-01-01', periods=periods, freq='MS')
        
        # UK volume index (based on EDA: 117-121 range, 3.41% growth, seasonal patterns)
        uk_base = 118
        uk_trend = np.linspace(0, uk_base * 0.0341, periods)  # 3.41% total growth
        uk_seasonal = uk_base * 0.02 * np.sin(2 * np.pi * np.arange(periods) / 12)
        uk_noise = np.random.normal(0, uk_base * 0.008, periods)
        
        # Add outliers (from EDA: 2 UK outliers detected)
        uk_outliers = np.zeros(periods)
        uk_outliers[8] = -uk_base * 0.015   # April 2022 dip
        uk_outliers[15] = uk_base * 0.012   # November 2022 spike
        
        uk_values = uk_base + uk_trend + uk_seasonal + uk_noise + uk_outliers
        uk_series = pd.Series(uk_values, index=dates, name='UK_volume_index')
        
        # US sales value (based on EDA: 665-693k range, 1.86% growth, higher volatility)
        us_base = 670000
        us_trend = np.linspace(0, us_base * 0.0186, periods)  # 1.86% total growth
        us_seasonal = us_base * 0.015 * np.sin(2 * np.pi * np.arange(periods) / 12 + 0.3)
        
        # UK correlation with 1-month lag (from correlation analysis)
        us_uk_influence = np.zeros(periods)
        for i in range(1, periods):
            uk_normalized = (uk_values[i-1] - uk_base) / uk_base
            us_uk_influence[i] = us_base * 0.02 * uk_normalized  # 2% UK influence
        
        us_noise = np.random.normal(0, us_base * 0.015, periods)  # Higher volatility
        
        # Add US outlier (from EDA: 1 US outlier detected)
        us_outliers = np.zeros(periods)
        us_outliers[12] = us_base * 0.008  # January 2023 outlier
        
        us_values = us_base + us_trend + us_seasonal + us_uk_influence + us_noise + us_outliers
        us_series = pd.Series(us_values, index=dates, name='US_sales_value')
        
        logger.info("Created synthetic data with realistic characteristics")
        logger.info(f"  UK: {uk_values.min():.1f} to {uk_values.max():.1f} (growth: {((uk_values[-1]/uk_values[0])-1)*100:.1f}%)")
        logger.info(f"  US: {us_values.min():.0f} to {us_values.max():.0f} (growth: {((us_values[-1]/us_values[0])-1)*100:.1f}%)")
        
        return {'UK_volume_index': uk_series, 'US_sales_value': us_series}


class SimpleModelImplementations:
    """Simple implementations of forecasting models for demonstration."""
    
    @staticmethod
    def naive_forecast(train_data: pd.Series, horizon: int) -> Dict[str, List[float]]:
        """Naive forecast (last value repeated)."""
        last_value = train_data.iloc[-1]
        forecast = [last_value] * horizon
        # Simple confidence intervals based on historical volatility
        volatility = train_data.pct_change().std() * train_data.iloc[-1]
        lower_ci = [last_value - 1.96 * volatility] * horizon
        upper_ci = [last_value + 1.96 * volatility] * horizon
        
        return {
            'forecast': forecast,
            'lower_ci': lower_ci,
            'upper_ci': upper_ci,
            'model_name': 'naive'
        }
    
    @staticmethod
    def seasonal_naive_forecast(train_data: pd.Series, horizon: int, season_length: int = 12) -> Dict[str, List[float]]:
        """Seasonal naive forecast (same month last year)."""
        forecast = []
        lower_ci = []
        upper_ci = []
        
        for h in range(horizon):
            # Get seasonal lag
            seasonal_idx = len(train_data) - season_length + (h % season_length)
            if seasonal_idx >= 0:
                seasonal_value = train_data.iloc[seasonal_idx]
            else:
                seasonal_value = train_data.iloc[-1]  # Fallback to last value
            
            forecast.append(seasonal_value)
            
            # Confidence intervals based on seasonal volatility
            if len(train_data) >= season_length:
                seasonal_volatility = train_data.iloc[-season_length:].std()
                lower_ci.append(seasonal_value - 1.96 * seasonal_volatility)
                upper_ci.append(seasonal_value + 1.96 * seasonal_volatility)
            else:
                volatility = train_data.std()
                lower_ci.append(seasonal_value - 1.96 * volatility)
                upper_ci.append(seasonal_value + 1.96 * volatility)
        
        return {
            'forecast': forecast,
            'lower_ci': lower_ci,
            'upper_ci': upper_ci,
            'model_name': 'seasonal_naive'
        }
    
    @staticmethod
    def linear_trend_forecast(train_data: pd.Series, horizon: int) -> Dict[str, List[float]]:
        """Linear trend forecast."""
        # Fit linear trend
        x = np.arange(len(train_data))
        y = train_data.values
        
        # Simple linear regression
        x_mean = x.mean()
        y_mean = y.mean()
        slope = np.sum((x - x_mean) * (y - y_mean)) / np.sum((x - x_mean) ** 2)
        intercept = y_mean - slope * x_mean
        
        # Generate forecasts
        forecast_x = np.arange(len(train_data), len(train_data) + horizon)
        forecast = [intercept + slope * fx for fx in forecast_x]
        
        # Confidence intervals based on residual standard error
        fitted_values = intercept + slope * x
        residuals = y - fitted_values
        mse = np.mean(residuals ** 2)
        se_forecast = np.sqrt(mse * (1 + 1/len(train_data) + (forecast_x - x_mean)**2 / np.sum((x - x_mean)**2)))
        
        lower_ci = [f - 1.96 * se for f, se in zip(forecast, se_forecast)]
        upper_ci = [f + 1.96 * se for f, se in zip(forecast, se_forecast)]
        
        return {
            'forecast': forecast,
            'lower_ci': lower_ci,
            'upper_ci': upper_ci,
            'model_name': 'linear_trend'
        }
    
    @staticmethod
    def exponential_smoothing_forecast(train_data: pd.Series, horizon: int, alpha: float = 0.3) -> Dict[str, List[float]]:
        """Simple exponential smoothing."""
        # Calculate smoothed values
        smoothed = [train_data.iloc[0]]
        for i in range(1, len(train_data)):
            smoothed_value = alpha * train_data.iloc[i] + (1 - alpha) * smoothed[i-1]
            smoothed.append(smoothed_value)
        
        # Forecast is the last smoothed value
        last_smoothed = smoothed[-1]
        forecast = [last_smoothed] * horizon
        
        # Confidence intervals based on smoothing error variance
        residuals = train_data.values - np.array(smoothed)
        variance = np.var(residuals)
        se_forecast = np.sqrt(variance)
        
        lower_ci = [last_smoothed - 1.96 * se_forecast] * horizon
        upper_ci = [last_smoothed + 1.96 * se_forecast] * horizon
        
        return {
            'forecast': forecast,
            'lower_ci': lower_ci,
            'upper_ci': upper_ci,
            'model_name': 'exponential_smoothing'
        }


def train_and_evaluate_model(
    train_data: pd.Series, 
    test_data: pd.Series,
    model_func: callable,
    model_name: str
) -> Dict[str, Any]:
    """Train a model and evaluate its performance."""
    
    try:
        # Generate forecast
        horizon = len(test_data)
        forecast_result = model_func(train_data, horizon)
        
        # Calculate metrics
        actual = test_data.values
        predicted = forecast_result['forecast'][:len(actual)]
        lower_ci = forecast_result['lower_ci'][:len(actual)]
        upper_ci = forecast_result['upper_ci'][:len(actual)]
        
        # Performance metrics
        metrics = calculate_forecast_metrics(actual, predicted)
        
        # Coverage metric
        within_ci = np.logical_and(actual >= lower_ci, actual <= upper_ci)
        coverage = np.mean(within_ci)
        
        # Additional metrics
        bias = np.mean(predicted - actual)
        
        return {
            'model_name': model_name,
            'train_size': len(train_data),
            'test_size': len(test_data),
            'metrics': metrics,
            'coverage': coverage,
            'bias': bias,
            'forecast': predicted,
            'actual': actual,
            'lower_ci': lower_ci,
            'upper_ci': upper_ci,
            'success': True
        }
        
    except Exception as e:
        logger.error(f"Model {model_name} training failed: {str(e)}")
        return {
            'model_name': model_name,
            'success': False,
            'error': str(e)
        }


def run_cross_validation_experiment(
    series: pd.Series,
    series_name: str,
    models: Dict[str, callable]
) -> Dict[str, Any]:
    """Run cross-validation experiment for model comparison."""
    
    logger.info(f"Running cross-validation for {series_name}")
    
    # Create rolling-origin splits for cross-validation
    # Adjust parameters based on data length
    data_length = len(series)
    
    if data_length >= 18:
        # Standard configuration for sufficient data
        split_config = SplitConfig(
            test_size=3,
            min_train_size=12,
            step_size=2,
            gap=1,
            max_splits=5
        )
    elif data_length >= 15:
        # Adjusted for limited data
        split_config = SplitConfig(
            test_size=2,        # Shorter test windows
            min_train_size=10,  # Shorter minimum training
            step_size=1,        # Smaller steps
            gap=0,              # No gap for limited data
            max_splits=3        # Fewer splits
        )
    else:
        # Very limited data - use simple split
        logger.warning(f"Data too short for rolling origin ({data_length} periods), using simple split")
        split_config = SplitConfig(
            test_size=max(1, data_length // 4),  # 25% for test
            gap=0
        )
        splitter = SplitterFactory.create_splitter('simple', split_config)
        splits = splitter.split(series)
        
        # Convert to format expected by the rest of the function
        # Run single evaluation instead of cross-validation
        logger.info(f"Created 1 simple split for evaluation")
        
        cv_results = {
            'series_name': series_name,
            'n_splits': 1,
            'model_results': {},
            'summary_metrics': {}
        }
        
        # Test each model on single split
        split = splits[0]
        for model_name, model_func in models.items():
            logger.info(f"  Testing {model_name}")
            
            result = train_and_evaluate_model(
                split.train_data, 
                split.test_data,
                model_func,
                model_name
            )
            
            if result['success']:
                result['split_id'] = 0
                result['train_period'] = f"{split.train_start.strftime('%Y-%m')} to {split.train_end.strftime('%Y-%m')}"
                result['test_period'] = f"{split.test_start.strftime('%Y-%m')} to {split.test_end.strftime('%Y-%m')}"
                
                cv_results['model_results'][model_name] = [result]
                
                # Create summary from single result
                metrics = result['metrics']
                summary = {}
                for metric in ['mae', 'rmse', 'mape']:
                    if not np.isnan(metrics[metric]):
                        summary[metric] = {
                            'mean': metrics[metric],
                            'std': 0.0,  # Single observation
                            'median': metrics[metric],
                            'min': metrics[metric],
                            'max': metrics[metric]
                        }
                
                summary['coverage'] = {'mean': result['coverage'], 'std': 0.0}
                summary['bias'] = {'mean': result['bias'], 'std': 0.0}
                
                cv_results['summary_metrics'][model_name] = summary
                
                logger.info(f"    Single split: MAE={result['metrics']['mae']:.2f}, MAPE={result['metrics']['mape']:.1f}%, Coverage={result['coverage']:.1%}")
            else:
                logger.warning(f"    Model failed: {result['error']}")
        
        return cv_results
    
    splitter = SplitterFactory.create_splitter('rolling_origin', split_config)
    splits = splitter.split(series)
    
    logger.info(f"Created {len(splits)} cross-validation splits")
    
    # Results storage
    cv_results = {
        'series_name': series_name,
        'n_splits': len(splits),
        'model_results': {},
        'summary_metrics': {}
    }
    
    # Test each model
    for model_name, model_func in models.items():
        logger.info(f"  Testing {model_name}")
        
        model_results = []
        
        for i, split in enumerate(splits):
            result = train_and_evaluate_model(
                split.train_data, 
                split.test_data,
                model_func,
                model_name
            )
            
            if result['success']:
                result['split_id'] = i
                result['train_period'] = f"{split.train_start.strftime('%Y-%m')} to {split.train_end.strftime('%Y-%m')}"
                result['test_period'] = f"{split.test_start.strftime('%Y-%m')} to {split.test_end.strftime('%Y-%m')}"
                model_results.append(result)
                
                logger.info(f"    Split {i}: MAE={result['metrics']['mae']:.2f}, MAPE={result['metrics']['mape']:.1f}%, Coverage={result['coverage']:.1%}")
            else:
                logger.warning(f"    Split {i}: Failed - {result['error']}")
        
        cv_results['model_results'][model_name] = model_results
        
        # Aggregate metrics
        if model_results:
            successful_results = [r for r in model_results if r['success']]
            
            if successful_results:
                summary = {}
                for metric in ['mae', 'rmse', 'mape']:
                    values = [r['metrics'][metric] for r in successful_results if not np.isnan(r['metrics'][metric])]
                    if values:
                        summary[metric] = {
                            'mean': np.mean(values),
                            'std': np.std(values),
                            'median': np.median(values),
                            'min': np.min(values),
                            'max': np.max(values)
                        }
                
                # Coverage statistics
                coverage_values = [r['coverage'] for r in successful_results if not np.isnan(r['coverage'])]
                if coverage_values:
                    summary['coverage'] = {
                        'mean': np.mean(coverage_values),
                        'std': np.std(coverage_values)
                    }
                
                # Bias statistics
                bias_values = [r['bias'] for r in successful_results if not np.isnan(r['bias'])]
                if bias_values:
                    summary['bias'] = {
                        'mean': np.mean(bias_values),
                        'std': np.std(bias_values)
                    }
                
                cv_results['summary_metrics'][model_name] = summary
                
                logger.info(f"  {model_name} Summary - MAPE: {summary.get('mape', {}).get('mean', 0):.1f}% ± {summary.get('mape', {}).get('std', 0):.1f}%")
    
    return cv_results


def compare_models(cv_results: Dict[str, Any]) -> Dict[str, Any]:
    """Compare model performance and rank them."""
    
    logger.info("Comparing model performance")
    
    # Extract model performance
    model_performance = {}
    
    for model_name, summary in cv_results['summary_metrics'].items():
        if 'mape' in summary and 'mean' in summary['mape']:
            model_performance[model_name] = {
                'mape_mean': summary['mape']['mean'],
                'mape_std': summary['mape']['std'],
                'mae_mean': summary.get('mae', {}).get('mean', np.nan),
                'rmse_mean': summary.get('rmse', {}).get('mean', np.nan),
                'coverage_mean': summary.get('coverage', {}).get('mean', np.nan),
                'bias_mean': summary.get('bias', {}).get('mean', np.nan)
            }
    
    # Rank models by MAPE
    ranked_models = sorted(
        model_performance.items(),
        key=lambda x: x[1]['mape_mean']
    )
    
    comparison = {
        'series_name': cv_results['series_name'],
        'model_rankings': [],
        'best_model': None,
        'performance_summary': model_performance
    }
    
    for rank, (model_name, perf) in enumerate(ranked_models, 1):
        model_ranking = {
            'rank': rank,
            'model_name': model_name,
            'mape': perf['mape_mean'],
            'mae': perf['mae_mean'],
            'rmse': perf['rmse_mean'],
            'coverage': perf['coverage_mean'],
            'bias': perf['bias_mean'],
            'performance_score': perf['mape_mean']  # Primary ranking metric
        }
        comparison['model_rankings'].append(model_ranking)
        
        logger.info(f"  #{rank}: {model_name} - MAPE: {perf['mape_mean']:.1f}%, Coverage: {perf['coverage_mean']:.1%}")
    
    if ranked_models:
        comparison['best_model'] = ranked_models[0][0]
        logger.info(f"  Best model: {comparison['best_model']}")
    
    return comparison


def create_performance_visualizations(results: Dict, save_dir: str):
    """Create performance visualization charts."""
    
    logger.info("Creating performance visualizations")
    
    try:
        import matplotlib.pyplot as plt
        import seaborn as sns
        
        save_path = Path(save_dir)
        save_path.mkdir(parents=True, exist_ok=True)
        
        # Model Performance Comparison
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Forecasting Model Performance Evaluation', fontsize=16)
        
        # Collect data for plotting
        series_names = list(results.keys())
        model_names = set()
        for series_results in results.values():
            if 'comparison' in series_results:
                model_names.update(series_results['comparison']['performance_summary'].keys())
        
        model_names = sorted(list(model_names))
        
        # MAPE comparison
        ax = axes[0, 0]
        mape_data = []
        for series_name in series_names:
            if 'comparison' in results[series_name]:
                for model_name in model_names:
                    perf = results[series_name]['comparison']['performance_summary'].get(model_name, {})
                    mape = perf.get('mape_mean', np.nan)
                    if not np.isnan(mape):
                        mape_data.append([series_name, model_name, mape])
        
        if mape_data:
            mape_df = pd.DataFrame(mape_data, columns=['Series', 'Model', 'MAPE'])
            mape_pivot = mape_df.pivot(index='Series', columns='Model', values='MAPE')
            sns.heatmap(mape_pivot, annot=True, fmt='.1f', cmap='RdYlGn_r', ax=ax)
            ax.set_title('MAPE Comparison (%)')
        
        # Coverage comparison
        ax = axes[0, 1]
        coverage_data = []
        for series_name in series_names:
            if 'comparison' in results[series_name]:
                for model_name in model_names:
                    perf = results[series_name]['comparison']['performance_summary'].get(model_name, {})
                    coverage = perf.get('coverage_mean', np.nan) * 100  # Convert to percentage
                    if not np.isnan(coverage):
                        coverage_data.append([series_name, model_name, coverage])
        
        if coverage_data:
            cov_df = pd.DataFrame(coverage_data, columns=['Series', 'Model', 'Coverage'])
            cov_pivot = cov_df.pivot(index='Series', columns='Model', values='Coverage')
            sns.heatmap(cov_pivot, annot=True, fmt='.1f', cmap='RdYlBu_r', ax=ax)
            ax.set_title('Confidence Interval Coverage (%)')
            ax.axhline(y=0.95, color='red', linestyle='--', alpha=0.7)  # Target 95%
        
        # Model rankings bar chart
        ax = axes[1, 0]
        if len(series_names) > 0 and 'comparison' in results[series_names[0]]:
            rankings = results[series_names[0]]['comparison']['model_rankings']
            models = [r['model_name'] for r in rankings]
            mapes = [r['mape'] for r in rankings]
            
            bars = ax.bar(models, mapes, color=['green' if i == 0 else 'orange' if i == 1 else 'lightblue' for i in range(len(mapes))])
            ax.set_ylabel('MAPE (%)')
            ax.set_title(f'{series_names[0]} - Model Performance')
            ax.tick_params(axis='x', rotation=45)
            
            # Add value labels on bars
            for bar, mape in zip(bars, mapes):
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height + height*0.01,
                       f'{mape:.1f}%', ha='center', va='bottom')
        
        # Forecast vs Actual (best model)
        ax = axes[1, 1]
        if len(series_names) > 0 and 'cv_results' in results[series_names[0]]:
            cv_results = results[series_names[0]]['cv_results']
            if 'comparison' in results[series_names[0]]:
                best_model = results[series_names[0]]['comparison']['best_model']
                
                if best_model and best_model in cv_results['model_results']:
                    model_results = cv_results['model_results'][best_model]
                    
                    if model_results:
                        # Use first successful result
                        result = model_results[0]
                        actual = result['actual']
                        forecast = result['forecast']
                        
                        ax.plot(actual, 'o-', label='Actual', color='blue')
                        ax.plot(forecast, 's--', label='Forecast', color='red')
                        ax.fill_between(range(len(actual)), result['lower_ci'], result['upper_ci'], 
                                       alpha=0.2, color='red', label='95% CI')
                        ax.set_xlabel('Time Step')
                        ax.set_ylabel('Value')
                        ax.set_title(f'{best_model} - Forecast vs Actual')
                        ax.legend()
                        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(save_path / 'model_performance_evaluation.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Performance visualizations saved to {save_path}")
        
    except ImportError:
        logger.warning("Matplotlib/seaborn not available, skipping visualizations")
    except Exception as e:
        logger.error(f"Visualization creation failed: {str(e)}")


def save_training_results(results: Dict, save_dir: str):
    """Save comprehensive training and evaluation results."""
    
    save_path = Path(save_dir)
    save_path.mkdir(parents=True, exist_ok=True)
    
    # Main results file
    with open(save_path / 'model_training_evaluation_results.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    # Create summary CSV
    summary_data = []
    for series_name, series_results in results.items():
        if 'comparison' in series_results:
            for ranking in series_results['comparison']['model_rankings']:
                summary_data.append({
                    'Series': series_name,
                    'Model': ranking['model_name'],
                    'Rank': ranking['rank'],
                    'MAPE': ranking['mape'],
                    'MAE': ranking['mae'],
                    'RMSE': ranking['rmse'],
                    'Coverage': ranking['coverage'],
                    'Bias': ranking['bias']
                })
    
    if summary_data:
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_csv(save_path / 'model_performance_summary.csv', index=False)
    
    # Best models summary
    best_models = {}
    for series_name, series_results in results.items():
        if 'comparison' in series_results and series_results['comparison']['best_model']:
            best_models[series_name] = {
                'best_model': series_results['comparison']['best_model'],
                'performance': series_results['comparison']['model_rankings'][0] if series_results['comparison']['model_rankings'] else None
            }
    
    with open(save_path / 'best_models_summary.json', 'w') as f:
        json.dump(best_models, f, indent=2, default=str)
    
    logger.info(f"Training results saved to {save_path}")


def main():
    """Run the complete model training and evaluation workflow."""
    
    print("🚂 FORECASTING MODEL TRAINING AND EVALUATION")
    print("=" * 70)
    print("Training and evaluating forecasting models using time-series")
    print("aware cross-validation with proper performance metrics.")
    
    # Setup
    results_dir = Path('data/processed/forecasts/model_evaluation')
    results_dir.mkdir(parents=True, exist_ok=True)
    Path('logs').mkdir(exist_ok=True)
    
    try:
        # 1. Initialize trainer and load data
        logger.info("Step 1: Loading data")
        trainer = ModelTrainer({})
        series_dict = trainer.load_retail_data()
        
        # 2. Define models to test
        logger.info("Step 2: Defining models")
        models = {
            'naive': SimpleModelImplementations.naive_forecast,
            'seasonal_naive': SimpleModelImplementations.seasonal_naive_forecast,
            'linear_trend': SimpleModelImplementations.linear_trend_forecast,
            'exponential_smoothing': SimpleModelImplementations.exponential_smoothing_forecast
        }
        
        logger.info(f"Testing {len(models)} model types: {list(models.keys())}")
        
        # 3. Run experiments for each series
        logger.info("Step 3: Running cross-validation experiments")
        all_results = {}
        
        for series_name, series_data in series_dict.items():
            logger.info(f"\nProcessing {series_name}")
            
            # Run cross-validation
            cv_results = run_cross_validation_experiment(series_data, series_name, models)
            
            # Compare models
            comparison = compare_models(cv_results)
            
            all_results[series_name] = {
                'series_info': {
                    'name': series_name,
                    'length': len(series_data),
                    'date_range': f"{series_data.index[0].strftime('%Y-%m')} to {series_data.index[-1].strftime('%Y-%m')}",
                    'mean_value': series_data.mean(),
                    'std_value': series_data.std()
                },
                'cv_results': cv_results,
                'comparison': comparison
            }
        
        # 4. Create visualizations
        logger.info("Step 4: Creating visualizations")
        viz_dir = results_dir / 'visualizations'
        create_performance_visualizations(all_results, str(viz_dir))
        
        # 5. Save results
        logger.info("Step 5: Saving results")
        save_training_results(all_results, str(results_dir))
        
        # 6. Display summary
        print("\n" + "=" * 70)
        print("📊 TRAINING AND EVALUATION SUMMARY")
        print("=" * 70)
        
        total_experiments = 0
        for series_results in all_results.values():
            total_experiments += series_results['cv_results']['n_splits'] * len(models)
        
        print(f"\n✅ Training completed successfully!")
        print(f"   • Series analyzed: {len(series_dict)}")
        print(f"   • Models tested: {len(models)}")
        print(f"   • Total experiments: {total_experiments}")
        
        print(f"\n🏆 Best Models by Series:")
        for series_name, results in all_results.items():
            if 'comparison' in results and results['comparison']['best_model']:
                best_model = results['comparison']['best_model']
                best_perf = results['comparison']['model_rankings'][0]
                print(f"   {series_name}: {best_model}")
                print(f"     MAPE: {best_perf['mape']:.1f}% | Coverage: {best_perf['coverage']:.1%}")
        
        print(f"\n📈 Performance Standards Assessment:")
        for series_name, results in all_results.items():
            if 'comparison' in results:
                best_mape = results['comparison']['model_rankings'][0]['mape']
                if best_mape < 5:
                    status = "🟢 Excellent"
                elif best_mape < 10:
                    status = "🟡 Good"
                else:
                    status = "🔴 Needs improvement"
                print(f"   {series_name}: {status} ({best_mape:.1f}% MAPE)")
        
        print(f"\n📁 Results Location:")
        print(f"   • Detailed results: {results_dir}/model_training_evaluation_results.json")
        print(f"   • Performance summary: {results_dir}/model_performance_summary.csv")
        print(f"   • Best models: {results_dir}/best_models_summary.json")
        print(f"   • Visualizations: {viz_dir}/")
        
        print(f"\n🎯 Key Insights:")
        print(f"   • Baseline models implemented and tested")
        print(f"   • Cross-validation prevents overfitting")
        print(f"   • Performance metrics provide objective comparison")
        print(f"   • Confidence intervals quantify uncertainty")
        
        print(f"\n📝 Next Steps:")
        print(f"1. Review results and select best performing models")
        print(f"2. Consider advanced models (Prophet, ARIMA) if baseline performance insufficient")
        print(f"3. Implement production forecasting pipeline")
        print(f"4. Set up model monitoring and retraining")
        
        return True
        
    except Exception as e:
        logger.error(f"Model training and evaluation failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)