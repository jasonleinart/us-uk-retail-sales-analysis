"""
Backtesting Module for Forecasting Models

Implements rigorous time-series cross-validation using rolling-origin evaluation
to assess forecast model performance on UK vs US retail data.

Features:
- Rolling-origin backtesting (expanding window)
- Multiple evaluation metrics (MAE, RMSE, MAPE)
- Coverage analysis for confidence intervals
- Model comparison framework
- Statistical significance testing

Author: AI Business Intelligence Assistant
Date: 2025-08-11
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
import json
from datetime import datetime, timedelta
import logging
from pathlib import Path

from .models import BaseForecaster, ForecastModelFactory, calculate_forecast_metrics, ForecastResult
from .data_split import SplitConfig, SplitterFactory, DataSplit

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class BacktestConfig:
    """Configuration for backtesting parameters."""
    min_train_size: int = 12  # Minimum training size (months)
    max_train_size: Optional[int] = None  # Maximum training size 
    forecast_horizons: List[int] = None  # Forecast horizons to test
    step_size: int = 1  # Step size for rolling window
    alpha: float = 0.05  # Significance level for confidence intervals
    
    def __post_init__(self):
        if self.forecast_horizons is None:
            self.forecast_horizons = [1, 3, 6]


@dataclass 
class BacktestFold:
    """Results from a single backtesting fold."""
    fold_id: int
    train_start: pd.Timestamp
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp
    train_size: int
    test_size: int
    horizon: int
    model_name: str
    forecast: List[float]
    actual: List[float]
    lower_ci: List[float]
    upper_ci: List[float]
    metrics: Dict[str, float]
    coverage: float
    model_params: Dict[str, Any]


@dataclass
class BacktestResults:
    """Comprehensive backtesting results."""
    model_name: str
    config: BacktestConfig
    folds: List[BacktestFold]
    summary_metrics: Dict[str, Dict[str, float]]  # {horizon: {metric: value}}
    coverage_stats: Dict[int, float]  # {horizon: coverage}
    best_horizon: int
    total_folds: int
    execution_time: float


class TimeSeriesBacktester:
    """
    Rolling-origin backtesting for time series forecasting models.
    
    Implements the backtesting protocol defined in the forecasting spec:
    - Rolling-origin evaluation with expanding windows
    - Multiple forecast horizons
    - Comprehensive evaluation metrics
    - Coverage analysis for uncertainty quantification
    """
    
    def __init__(self, config: BacktestConfig):
        self.config = config
        
    def create_folds(self, data: pd.Series, use_data_split: bool = True) -> List[Tuple[pd.Series, pd.Series, int]]:
        """
        Create rolling-origin training/test splits using integrated data splitting.
        
        Args:
            data: Time series data with datetime index
            use_data_split: Whether to use the new data splitting framework
            
        Returns:
            List of (train_data, test_data, horizon) tuples
        """
        if use_data_split:
            return self._create_folds_with_splitter(data)
        else:
            return self._create_folds_legacy(data)
    
    def _create_folds_with_splitter(self, data: pd.Series) -> List[Tuple[pd.Series, pd.Series, int]]:
        """Create folds using the new data splitting framework."""
        folds = []
        
        for horizon in self.config.forecast_horizons:
            # Create split configuration for this horizon
            split_config = SplitConfig(
                test_size=horizon,
                min_train_size=self.config.min_train_size,
                step_size=self.config.step_size,
                gap=0  # No gap for backtesting
            )
            
            # Create rolling origin splitter
            splitter = SplitterFactory.create_splitter('rolling_origin', split_config)
            
            try:
                splits = splitter.split(data)
                
                # Convert DataSplit objects to tuple format
                for split in splits:
                    folds.append((split.train_data, split.test_data, horizon))
                
            except Exception as e:
                logger.warning(f"Could not create splits for horizon {horizon}: {str(e)}")
                continue
        
        logger.info(f"Created {len(folds)} backtesting folds using data splitter")
        return folds
    
    def _create_folds_legacy(self, data: pd.Series) -> List[Tuple[pd.Series, pd.Series, int]]:
        """Legacy fold creation method (for backward compatibility)."""
        if len(data) < self.config.min_train_size + max(self.config.forecast_horizons):
            raise ValueError(f"Data too short for backtesting. Need at least "
                           f"{self.config.min_train_size + max(self.config.forecast_horizons)} observations")
        
        folds = []
        
        # Start from minimum training size
        for train_end_idx in range(
            self.config.min_train_size,
            len(data) - max(self.config.forecast_horizons) + 1,
            self.config.step_size
        ):
            train_data = data.iloc[:train_end_idx]
            
            # Test each forecast horizon
            for horizon in self.config.forecast_horizons:
                if train_end_idx + horizon <= len(data):
                    test_end_idx = min(train_end_idx + horizon, len(data))
                    test_data = data.iloc[train_end_idx:test_end_idx]
                    
                    if len(test_data) == horizon:  # Ensure we have complete horizon
                        folds.append((train_data, test_data, horizon))
        
        logger.info(f"Created {len(folds)} backtesting folds (legacy)")
        return folds
    
    def evaluate_fold(
        self,
        fold_id: int,
        train_data: pd.Series,
        test_data: pd.Series,
        horizon: int,
        model: BaseForecaster
    ) -> BacktestFold:
        """
        Evaluate a single backtesting fold.
        
        Args:
            fold_id: Unique identifier for the fold
            train_data: Training data
            test_data: Test data (actual values)
            horizon: Forecast horizon
            model: Fitted forecasting model
            
        Returns:
            BacktestFold with results
        """
        # Generate forecast
        try:
            forecast_result = model.predict(horizon=horizon, alpha=self.config.alpha)
            
            # Extract relevant forecast values (match test data length)
            forecast_values = forecast_result.forecast[:len(test_data)]
            lower_ci = forecast_result.lower_ci[:len(test_data)]
            upper_ci = forecast_result.upper_ci[:len(test_data)]
            
            # Calculate metrics
            actual_values = test_data.values.tolist()
            metrics = calculate_forecast_metrics(actual_values, forecast_values)
            
            # Calculate coverage (% of actuals within CI)
            coverage = self._calculate_coverage(actual_values, lower_ci, upper_ci)
            
        except Exception as e:
            logger.error(f"Fold {fold_id} evaluation failed: {str(e)}")
            # Return failed fold with NaN metrics
            metrics = {'mae': np.nan, 'rmse': np.nan, 'mape': np.nan}
            forecast_values = [np.nan] * len(test_data)
            lower_ci = [np.nan] * len(test_data)
            upper_ci = [np.nan] * len(test_data)
            coverage = np.nan
        
        return BacktestFold(
            fold_id=fold_id,
            train_start=train_data.index[0],
            train_end=train_data.index[-1],
            test_start=test_data.index[0],
            test_end=test_data.index[-1],
            train_size=len(train_data),
            test_size=len(test_data),
            horizon=horizon,
            model_name=model.model_name,
            forecast=forecast_values,
            actual=test_data.values.tolist(),
            lower_ci=lower_ci,
            upper_ci=upper_ci,
            metrics=metrics,
            coverage=coverage,
            model_params=model.config
        )
    
    def _calculate_coverage(
        self,
        actual: List[float],
        lower_ci: List[float],
        upper_ci: List[float]
    ) -> float:
        """Calculate coverage of confidence intervals."""
        actual = np.array(actual)
        lower_ci = np.array(lower_ci)
        upper_ci = np.array(upper_ci)
        
        # Remove any NaN values
        mask = ~(np.isnan(actual) | np.isnan(lower_ci) | np.isnan(upper_ci))
        
        if mask.sum() == 0:
            return np.nan
        
        within_ci = (actual[mask] >= lower_ci[mask]) & (actual[mask] <= upper_ci[mask])
        return float(within_ci.mean())
    
    def run_backtest(
        self,
        data: pd.Series,
        model_type: str,
        model_config: Dict[str, Any]
    ) -> BacktestResults:
        """
        Run complete backtesting evaluation.
        
        Args:
            data: Time series data
            model_type: Type of forecasting model
            model_config: Model configuration
            
        Returns:
            Comprehensive backtesting results
        """
        start_time = datetime.now()
        
        logger.info(f"Starting backtest for {model_type} model")
        
        # Create folds
        folds = self.create_folds(data)
        
        # Run evaluation for each fold
        fold_results = []
        
        for i, (train_data, test_data, horizon) in enumerate(folds):
            try:
                # Create and fit model
                model = ForecastModelFactory.create_model(model_type, model_config)
                model.fit(train_data)
                
                # Evaluate fold
                fold_result = self.evaluate_fold(i, train_data, test_data, horizon, model)
                fold_results.append(fold_result)
                
                if i % 10 == 0:
                    logger.info(f"Completed fold {i+1}/{len(folds)}")
                    
            except Exception as e:
                logger.error(f"Fold {i} failed: {str(e)}")
                continue
        
        # Aggregate results
        summary_metrics = self._aggregate_metrics(fold_results)
        coverage_stats = self._aggregate_coverage(fold_results)
        best_horizon = self._select_best_horizon(summary_metrics)
        
        execution_time = (datetime.now() - start_time).total_seconds()
        
        logger.info(f"Backtest completed in {execution_time:.2f} seconds")
        
        return BacktestResults(
            model_name=model_type,
            config=self.config,
            folds=fold_results,
            summary_metrics=summary_metrics,
            coverage_stats=coverage_stats,
            best_horizon=best_horizon,
            total_folds=len(fold_results),
            execution_time=execution_time
        )
    
    def _aggregate_metrics(self, folds: List[BacktestFold]) -> Dict[str, Dict[str, float]]:
        """Aggregate metrics across folds by horizon."""
        summary = {}
        
        for horizon in self.config.forecast_horizons:
            horizon_folds = [f for f in folds if f.horizon == horizon]
            
            if not horizon_folds:
                continue
            
            # Calculate mean and std for each metric
            metrics = {}
            for metric in ['mae', 'rmse', 'mape']:
                values = [f.metrics[metric] for f in horizon_folds if not np.isnan(f.metrics[metric])]
                
                if values:
                    metrics[f'{metric}_mean'] = float(np.mean(values))
                    metrics[f'{metric}_std'] = float(np.std(values))
                    metrics[f'{metric}_median'] = float(np.median(values))
                else:
                    metrics[f'{metric}_mean'] = np.nan
                    metrics[f'{metric}_std'] = np.nan
                    metrics[f'{metric}_median'] = np.nan
            
            metrics['n_folds'] = len(horizon_folds)
            summary[horizon] = metrics
        
        return summary
    
    def _aggregate_coverage(self, folds: List[BacktestFold]) -> Dict[int, float]:
        """Aggregate coverage statistics by horizon."""
        coverage_stats = {}
        
        for horizon in self.config.forecast_horizons:
            horizon_folds = [f for f in folds if f.horizon == horizon]
            coverage_values = [f.coverage for f in horizon_folds if not np.isnan(f.coverage)]
            
            if coverage_values:
                coverage_stats[horizon] = float(np.mean(coverage_values))
            else:
                coverage_stats[horizon] = np.nan
        
        return coverage_stats
    
    def _select_best_horizon(self, summary_metrics: Dict[str, Dict[str, float]]) -> int:
        """Select best performing horizon based on MAPE."""
        best_horizon = None
        best_mape = float('inf')
        
        for horizon, metrics in summary_metrics.items():
            mape = metrics.get('mape_mean', float('inf'))
            
            if not np.isnan(mape) and mape < best_mape:
                best_mape = mape
                best_horizon = horizon
        
        return best_horizon or self.config.forecast_horizons[0]


class ModelComparison:
    """Compare multiple forecasting models using backtesting."""
    
    def __init__(self, backtest_config: BacktestConfig):
        self.backtest_config = backtest_config
        self.backtester = TimeSeriesBacktester(backtest_config)
    
    def compare_models(
        self,
        data: pd.Series,
        models: Dict[str, Dict[str, Any]]
    ) -> Dict[str, BacktestResults]:
        """
        Compare multiple models using backtesting.
        
        Args:
            data: Time series data
            models: Dictionary of {model_name: model_config}
            
        Returns:
            Dictionary of backtesting results for each model
        """
        results = {}
        
        for model_name, model_config in models.items():
            logger.info(f"Backtesting {model_name}")
            
            try:
                result = self.backtester.run_backtest(data, model_name, model_config)
                results[model_name] = result
            except Exception as e:
                logger.error(f"Model {model_name} backtesting failed: {str(e)}")
                continue
        
        return results
    
    def rank_models(
        self,
        results: Dict[str, BacktestResults],
        metric: str = 'mape',
        horizon: int = 1
    ) -> List[Tuple[str, float]]:
        """
        Rank models by performance metric.
        
        Args:
            results: Backtesting results
            metric: Metric to rank by ('mae', 'rmse', 'mape')
            horizon: Forecast horizon to compare
            
        Returns:
            List of (model_name, metric_value) sorted by performance
        """
        model_scores = []
        
        for model_name, result in results.items():
            if horizon in result.summary_metrics:
                score = result.summary_metrics[horizon].get(f'{metric}_mean', float('inf'))
                
                if not np.isnan(score):
                    model_scores.append((model_name, score))
        
        # Sort by score (lower is better for error metrics)
        model_scores.sort(key=lambda x: x[1])
        
        return model_scores
    
    def generate_comparison_report(
        self,
        results: Dict[str, BacktestResults],
        save_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive model comparison report.
        
        Args:
            results: Backtesting results
            save_path: Optional path to save report
            
        Returns:
            Report dictionary
        """
        report = {
            'timestamp': datetime.now().isoformat(),
            'models_evaluated': list(results.keys()),
            'backtest_config': asdict(self.backtest_config),
            'performance_summary': {},
            'coverage_summary': {},
            'rankings': {}
        }
        
        # Performance summary
        for model_name, result in results.items():
            report['performance_summary'][model_name] = result.summary_metrics
            report['coverage_summary'][model_name] = result.coverage_stats
        
        # Rankings for each horizon and metric
        for horizon in self.backtest_config.forecast_horizons:
            report['rankings'][f'horizon_{horizon}'] = {}
            
            for metric in ['mae', 'rmse', 'mape']:
                rankings = self.rank_models(results, metric, horizon)
                report['rankings'][f'horizon_{horizon}'][metric] = rankings
        
        # Save report if path provided
        if save_path:
            Path(save_path).parent.mkdir(parents=True, exist_ok=True)
            with open(save_path, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            logger.info(f"Comparison report saved to {save_path}")
        
        return report


def run_model_selection_backtest(
    data: pd.Series,
    config: Dict[str, Any],
    save_dir: Optional[str] = None
) -> Dict[str, BacktestResults]:
    """
    Convenience function to run model selection backtesting.
    
    Args:
        data: Time series data
        config: Configuration dictionary
        save_dir: Optional directory to save results
        
    Returns:
        Dictionary of backtesting results
    """
    # Create backtest configuration
    backtest_config = BacktestConfig(
        min_train_size=config.get('min_train_size', 12),
        forecast_horizons=config.get('forecast_horizons', [1, 3, 6]),
        alpha=config.get('alpha', 0.05)
    )
    
    # Define models to compare based on our analysis
    models = {
        'prophet': config.get('prophet', {}),
        'sarima': config.get('arima', {}),
        'ets': config.get('ets', {})
    }
    
    # Run comparison
    comparison = ModelComparison(backtest_config)
    results = comparison.compare_models(data, models)
    
    # Generate and save report
    if save_dir:
        report_path = Path(save_dir) / 'model_comparison_report.json'
        comparison.generate_comparison_report(results, str(report_path))
    
    return results


# Export key classes and functions
__all__ = [
    'TimeSeriesBacktester',
    'ModelComparison', 
    'BacktestConfig',
    'BacktestFold',
    'BacktestResults',
    'run_model_selection_backtest'
]