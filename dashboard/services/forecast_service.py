"""
Forecast Data Service for UK vs US Retail Intelligence Dashboard
===============================================================

This module provides specialized services for loading, processing, and serving
forecast results from various modeling approaches (Prophet, ARIMA, etc.)
"""

import pandas as pd
import numpy as np
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union
import streamlit as st
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class ModelType(Enum):
    """Supported forecasting model types"""
    PROPHET = "prophet"
    ARIMA = "arima"
    ETS = "ets"
    NAIVE = "naive"
    AUTO = "auto"

@dataclass
class ForecastResult:
    """Container for forecast results"""
    country: str
    series_kind: str
    model_name: str
    forecast_origin: datetime
    forecast_periods: List[datetime]
    forecast_values: List[float]
    lower_ci: List[float]
    upper_ci: List[float]
    metrics: Dict[str, float]
    model_params: Dict[str, Any]
    success: bool
    error_message: Optional[str] = None

@dataclass
class ModelPerformance:
    """Model performance metrics"""
    model_name: str
    series_name: str
    mae: float
    rmse: float
    mape: float
    coverage: float
    bias: float
    n_splits: int
    avg_score: float

class ForecastDataService:
    """
    Service for loading and managing forecast results from various models
    Provides cached access to model outputs, performance metrics, and predictions
    """
    
    def __init__(self, data_dir: str = "./data"):
        # Adjust paths based on current working directory  
        current_dir = Path.cwd()
        if current_dir.name == 'dashboard':
            # Running from dashboard subdirectory
            data_dir = f"../{data_dir}"
            
        self.data_dir = Path(data_dir)
        self.forecast_dir = self.data_dir / 'processed' / 'forecasts'
        self.cache = {}
        
    def get_forecast_availability(self) -> Dict[str, Any]:
        """Check availability of forecast results"""
        availability = {
            'forecasts_available': False,
            'model_evaluation_available': False,
            'latest_forecast_date': None,
            'available_models': [],
            'available_series': [],
            'forecast_files': [],
            'evaluation_files': []
        }
        
        if not self.forecast_dir.exists():
            availability['error'] = f"Forecast directory not found: {self.forecast_dir}"
            return availability
        
        # Check for model evaluation results
        eval_dir = self.forecast_dir / 'model_evaluation'
        if eval_dir.exists():
            eval_files = list(eval_dir.glob('*.json'))
            if eval_files:
                availability['model_evaluation_available'] = True
                availability['evaluation_files'] = [str(f.name) for f in eval_files]
                
                # Try to extract latest evaluation date
                latest_eval = max(eval_files, key=lambda x: x.stat().st_mtime)
                availability['latest_evaluation_date'] = datetime.fromtimestamp(
                    latest_eval.stat().st_mtime
                ).strftime('%Y-%m-%d %H:%M')
        
        # Check for advanced model results  
        advanced_dir = self.forecast_dir / 'advanced_model_evaluation'
        if advanced_dir.exists():
            advanced_files = list(advanced_dir.glob('*.json'))
            if advanced_files:
                availability['advanced_evaluation_available'] = True
                availability['advanced_files'] = [str(f.name) for f in advanced_files]
        
        # Check for forecast output files
        forecast_files = list(self.forecast_dir.rglob('*.parquet')) + list(self.forecast_dir.rglob('forecast*.json'))
        if forecast_files:
            availability['forecasts_available'] = True
            availability['forecast_files'] = [str(f.relative_to(self.forecast_dir)) for f in forecast_files]
            
            latest_forecast = max(forecast_files, key=lambda x: x.stat().st_mtime)
            availability['latest_forecast_date'] = datetime.fromtimestamp(
                latest_forecast.stat().st_mtime
            ).strftime('%Y-%m-%d %H:%M')
        
        # Extract available models and series from evaluation data
        if availability['model_evaluation_available']:
            try:
                models, series = self._extract_model_series_info()
                availability['available_models'] = models
                availability['available_series'] = series
            except Exception as e:
                logger.warning(f"Could not extract model/series info: {e}")
        
        return availability
    
    def get_model_performance(self) -> List[ModelPerformance]:
        """Load and parse model performance results from evaluation files"""
        performance_results = []
        
        # Load from model evaluation results
        eval_file = self.forecast_dir / 'model_evaluation' / 'model_training_evaluation_results.json'
        if eval_file.exists():
            try:
                with open(eval_file, 'r') as f:
                    eval_data = json.load(f)
                
                for series_name, series_data in eval_data.items():
                    if 'cv_results' in series_data and 'model_results' in series_data['cv_results']:
                        model_results = series_data['cv_results']['model_results']
                        
                        for model_name, splits in model_results.items():
                            if splits:  # Ensure there are results
                                # Calculate average metrics across splits
                                metrics = self._aggregate_split_metrics(splits)
                                
                                performance_results.append(ModelPerformance(
                                    model_name=model_name,
                                    series_name=series_name,
                                    mae=metrics.get('mae', 0),
                                    rmse=metrics.get('rmse', 0),
                                    mape=metrics.get('mape', 0),
                                    coverage=metrics.get('coverage', 0),
                                    bias=metrics.get('bias', 0),
                                    n_splits=len(splits),
                                    avg_score=metrics.get('avg_score', 0)
                                ))
                
            except Exception as e:
                logger.error(f"Error loading model performance: {e}")
        
        # Load from advanced evaluation if available
        advanced_file = self.forecast_dir / 'advanced_model_evaluation' / 'advanced_model_results.json'
        if advanced_file.exists():
            try:
                performance_results.extend(self._load_advanced_performance(advanced_file))
            except Exception as e:
                logger.warning(f"Could not load advanced performance results: {e}")
        
        return performance_results
    
    def _aggregate_split_metrics(self, splits: List[Dict]) -> Dict[str, float]:
        """Aggregate metrics across cross-validation splits"""
        if not splits:
            return {}
        
        # Extract successful splits only
        successful_splits = [s for s in splits if s.get('success', False) and 'metrics' in s]
        
        if not successful_splits:
            return {}
        
        # Calculate averages
        metrics = {}
        for metric_name in ['mae', 'rmse', 'mape', 'coverage', 'bias']:
            values = [s['metrics'].get(metric_name, 0) for s in successful_splits if 'metrics' in s]
            if values:
                metrics[metric_name] = np.mean(values)
        
        # Calculate overall score (weighted combination)
        if 'mape' in metrics and 'coverage' in metrics:
            # Lower MAPE is better, higher coverage is better
            metrics['avg_score'] = (1 - min(metrics['mape'], 1.0)) * 0.7 + metrics['coverage'] * 0.3
        
        return metrics
    
    def _load_advanced_performance(self, file_path: Path) -> List[ModelPerformance]:
        """Load performance results from advanced evaluation file"""
        performance_results = []
        
        try:
            with open(file_path, 'r') as f:
                advanced_data = json.load(f)
            
            # Parse advanced results structure
            # (Structure may vary based on actual implementation)
            if 'model_comparison' in advanced_data:
                for comparison in advanced_data['model_comparison']:
                    performance_results.append(ModelPerformance(
                        model_name=comparison.get('model_name', 'unknown'),
                        series_name=comparison.get('series_name', 'unknown'),
                        mae=comparison.get('mae', 0),
                        rmse=comparison.get('rmse', 0),
                        mape=comparison.get('mape', 0),
                        coverage=comparison.get('coverage', 0),
                        bias=comparison.get('bias', 0),
                        n_splits=comparison.get('cv_folds', 0),
                        avg_score=comparison.get('overall_score', 0)
                    ))
        
        except Exception as e:
            logger.error(f"Error loading advanced performance: {e}")
        
        return performance_results
    
    def get_best_models(self) -> Dict[str, str]:
        """Get the best performing model for each series"""
        performance_data = self.get_model_performance()
        
        if not performance_data:
            return {}
        
        best_models = {}
        
        # Group by series and find best model
        series_groups = {}
        for perf in performance_data:
            if perf.series_name not in series_groups:
                series_groups[perf.series_name] = []
            series_groups[perf.series_name].append(perf)
        
        for series_name, performances in series_groups.items():
            # Sort by average score (higher is better)
            best_perf = max(performances, key=lambda x: x.avg_score)
            best_models[series_name] = best_perf.model_name
        
        return best_models
    
    def get_forecast_summary(self) -> Dict[str, Any]:
        """Get summary of forecast results and model performance"""
        availability = self.get_forecast_availability()
        performance_data = self.get_model_performance()
        
        summary = {
            'forecasts_available': availability['forecasts_available'],
            'models_evaluated': len(set(p.model_name for p in performance_data)),
            'series_forecasted': len(set(p.series_name for p in performance_data)),
            'best_models': self.get_best_models(),
            'average_performance': {},
            'forecast_horizon': 'Unknown',  # Would need to extract from actual forecasts
            'last_updated': availability.get('latest_evaluation_date', 'Unknown')
        }
        
        # Calculate average performance across all models
        if performance_data:
            summary['average_performance'] = {
                'mae': np.mean([p.mae for p in performance_data]),
                'rmse': np.mean([p.rmse for p in performance_data]),
                'mape': np.mean([p.mape for p in performance_data]),
                'coverage': np.mean([p.coverage for p in performance_data])
            }
        
        return summary
    
    def _extract_model_series_info(self) -> Tuple[List[str], List[str]]:
        """Extract available models and series from evaluation data"""
        models = set()
        series = set()
        
        eval_file = self.forecast_dir / 'model_evaluation' / 'model_training_evaluation_results.json'
        if eval_file.exists():
            try:
                with open(eval_file, 'r') as f:
                    data = json.load(f)
                
                for series_name, series_data in data.items():
                    series.add(series_name)
                    
                    if 'cv_results' in series_data and 'model_results' in series_data['cv_results']:
                        for model_name in series_data['cv_results']['model_results'].keys():
                            models.add(model_name)
            
            except Exception as e:
                logger.error(f"Error extracting model/series info: {e}")
        
        return sorted(list(models)), sorted(list(series))
    
    def get_model_comparison_data(self) -> pd.DataFrame:
        """Create a DataFrame suitable for model comparison visualizations"""
        performance_data = self.get_model_performance()
        
        if not performance_data:
            return pd.DataFrame()
        
        # Convert to DataFrame
        comparison_data = []
        for perf in performance_data:
            comparison_data.append({
                'model_name': perf.model_name,
                'series_name': perf.series_name,
                'mae': perf.mae,
                'rmse': perf.rmse,
                'mape': perf.mape,
                'coverage': perf.coverage,
                'bias': perf.bias,
                'avg_score': perf.avg_score,
                'n_splits': perf.n_splits
            })
        
        df = pd.DataFrame(comparison_data)
        
        # Add derived metrics
        if not df.empty:
            # Rank models by performance within each series
            df['rank'] = df.groupby('series_name')['avg_score'].rank(method='dense', ascending=False)
            
            # Add performance categories
            df['performance_category'] = pd.cut(
                df['avg_score'], 
                bins=[0, 0.3, 0.6, 0.8, 1.0], 
                labels=['Poor', 'Fair', 'Good', 'Excellent']
            )
        
        return df
    
    def get_forecast_data_for_chart(self, series_name: str, model_name: str = None) -> Optional[pd.DataFrame]:
        """
        Extract forecast data for charting
        Note: This is a placeholder as forecast storage format needs to be defined
        """
        # This would load actual forecast results if they were stored in a structured format
        # For now, return None to indicate forecasts are not yet available for charting
        
        logger.info(f"Forecast data retrieval not yet implemented for {series_name}")
        return None
    
    def validate_forecast_schema(self, forecast_data: Dict) -> bool:
        """Validate forecast data against expected schema"""
        required_fields = ['country', 'series_kind', 'model_name', 'forecast', 'lower_ci', 'upper_ci']
        
        try:
            if not isinstance(forecast_data, dict):
                return False
            
            for field in required_fields:
                if field not in forecast_data:
                    logger.warning(f"Missing required field: {field}")
                    return False
            
            # Validate array lengths match
            forecast = forecast_data['forecast']
            lower_ci = forecast_data['lower_ci']
            upper_ci = forecast_data['upper_ci']
            
            if not (len(forecast) == len(lower_ci) == len(upper_ci)):
                logger.warning("Forecast array lengths do not match")
                return False
            
            # Validate confidence intervals
            for f, l, u in zip(forecast, lower_ci, upper_ci):
                if not (l <= f <= u):
                    logger.warning(f"Invalid confidence interval: {l} <= {f} <= {u}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating forecast schema: {e}")
            return False

class ForecastVisualizationService:
    """Service for creating forecast-specific visualizations"""
    
    def __init__(self, forecast_service: ForecastDataService):
        self.forecast_service = forecast_service
    
    def create_model_performance_chart(self) -> pd.DataFrame:
        """Create data for model performance comparison chart"""
        return self.forecast_service.get_model_comparison_data()
    
    def get_performance_summary_stats(self) -> Dict[str, Any]:
        """Get summary statistics for model performance"""
        df = self.forecast_service.get_model_comparison_data()
        
        if df.empty:
            return {}
        
        stats = {
            'best_overall_model': df.loc[df['avg_score'].idxmax()]['model_name'] if not df.empty else 'N/A',
            'most_consistent_model': df.groupby('model_name')['avg_score'].std().idxmin() if not df.empty else 'N/A',
            'average_mape': df['mape'].mean(),
            'average_coverage': df['coverage'].mean(),
            'models_evaluated': df['model_name'].nunique(),
            'series_count': df['series_name'].nunique()
        }
        
        return stats

# Export classes for easy import
__all__ = [
    'ForecastDataService', 
    'ForecastVisualizationService',
    'ForecastResult', 
    'ModelPerformance',
    'ModelType'
]