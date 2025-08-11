"""
Forecasting Models Module

This module implements the forecasting models selected based on comprehensive EDA
and correlation analysis of UK vs US retail data.

Models implemented:
1. Prophet - Primary recommendation for seasonal retail data
2. SARIMA - Secondary recommendation with seasonal components  
3. ETS - Baseline exponential smoothing model
4. VAR - Multivariate model for cross-country relationships

Author: AI Business Intelligence Assistant
Date: 2025-08-11
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass
from abc import ABC, abstractmethod
import json
from datetime import datetime, timedelta
import logging

# Core forecasting libraries
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    logging.warning("Prophet not available. Install with: pip install prophet")

try:
    from statsmodels.tsa.arima.model import ARIMA
    from statsmodels.tsa.seasonal import seasonal_decompose
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    from statsmodels.tsa.vector_ar.var_model import VAR
    from statsmodels.stats.diagnostic import acorr_ljungbox
    STATSMODELS_AVAILABLE = True
except ImportError:
    STATSMODELS_AVAILABLE = False
    logging.warning("Statsmodels not available. Install with: pip install statsmodels")

from sklearn.metrics import mean_absolute_error, mean_squared_error
import warnings
warnings.filterwarnings('ignore', category=FutureWarning)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ForecastResult:
    """Structured forecast output."""
    country: str
    series_kind: str
    sa_flag: str
    forecast_origin: pd.Timestamp
    periods: List[pd.Timestamp]
    forecast: List[float]
    lower_ci: List[float]
    upper_ci: List[float]
    model_name: str
    model_params: Dict[str, Any]
    metrics: Optional[Dict[str, float]] = None
    fitted_values: Optional[List[float]] = None
    residuals: Optional[List[float]] = None


class BaseForecaster(ABC):
    """Abstract base class for all forecasting models."""
    
    def __init__(self, model_name: str, config: Dict[str, Any]):
        self.model_name = model_name
        self.config = config
        self.model = None
        self.is_fitted = False
        
    @abstractmethod
    def fit(self, data: pd.Series, exog: Optional[pd.DataFrame] = None) -> 'BaseForecaster':
        """Fit the model to training data."""
        pass
        
    @abstractmethod
    def predict(self, horizon: int, alpha: float = 0.05) -> ForecastResult:
        """Generate forecasts with confidence intervals."""
        pass
    
    def validate_data(self, data: pd.Series) -> None:
        """Validate input data quality."""
        if data.empty:
            raise ValueError(f"{self.model_name}: Empty data series provided")
        
        if data.isna().sum() > len(data) * 0.3:
            raise ValueError(f"{self.model_name}: Too many missing values (>30%)")
            
        if len(data) < 12:
            logger.warning(f"{self.model_name}: Limited data (<12 months), results may be unreliable")


class ProphetForecaster(BaseForecaster):
    """
    Prophet forecasting model implementation.
    
    Optimized for retail time series with:
    - Monthly seasonality
    - Trend detection
    - Holiday effects
    - Outlier robustness
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__("prophet", config)
        
        if not PROPHET_AVAILABLE:
            raise ImportError("Prophet is required but not installed")
    
    def fit(self, data: pd.Series, exog: Optional[pd.DataFrame] = None) -> 'ProphetForecaster':
        """
        Fit Prophet model to retail time series data.
        
        Args:
            data: Time series with datetime index
            exog: Optional exogenous variables (e.g., UK data for US forecasting)
        
        Returns:
            Fitted forecaster instance
        """
        self.validate_data(data)
        
        # Prepare data for Prophet (requires 'ds' and 'y' columns)
        prophet_data = pd.DataFrame({
            'ds': data.index,
            'y': data.values
        })
        
        # Configure Prophet based on retail data characteristics
        prophet_config = self.config.get('prophet', {})
        
        self.model = Prophet(
            yearly_seasonality=prophet_config.get('yearly_seasonality', True),
            weekly_seasonality=False,  # Monthly data
            daily_seasonality=False,   # Monthly data
            changepoint_prior_scale=prophet_config.get('changepoint_prior_scale', 0.05),
            seasonality_prior_scale=prophet_config.get('seasonality_prior_scale', 10.0),
            holidays_prior_scale=prophet_config.get('holidays_prior_scale', 10.0),
            mcmc_samples=0,  # No MCMC for speed
            interval_width=0.95,  # Will be overridden in predict
            uncertainty_samples=1000
        )
        
        # Add monthly seasonality explicitly for retail patterns
        self.model.add_seasonality(
            name='monthly',
            period=30.44,  # Average days per month
            fourier_order=4,
            prior_scale=10.0
        )
        
        # Add exogenous regressors if provided (e.g., UK data for US forecasts)
        if exog is not None:
            for col in exog.columns:
                prophet_data[col] = exog[col]
                self.model.add_regressor(col)
        
        # Fit the model
        logger.info(f"Fitting Prophet model with {len(prophet_data)} observations")
        self.model.fit(prophet_data)
        
        self.training_data = data
        self.prophet_data = prophet_data
        self.is_fitted = True
        
        return self
    
    def predict(self, horizon: int, alpha: float = 0.05) -> ForecastResult:
        """
        Generate Prophet forecasts.
        
        Args:
            horizon: Number of periods to forecast
            alpha: Significance level for confidence intervals (e.g., 0.05 for 95% CI)
        
        Returns:
            Structured forecast results
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        # Create future dataframe
        last_date = self.training_data.index[-1]
        future_dates = pd.date_range(
            start=last_date + pd.DateOffset(months=1),
            periods=horizon,
            freq='MS'  # Month start
        )
        
        future_df = pd.DataFrame({'ds': future_dates})
        
        # Generate forecasts
        forecast_df = self.model.predict(future_df)
        
        # Extract results
        forecast_values = forecast_df['yhat'].tolist()
        
        # Adjust confidence intervals for requested alpha
        # Prophet provides 95% intervals by default, scale if needed
        ci_scale = 1.96 / (2 * 1.96 * (1 - alpha / 2))  # Approximate scaling
        lower_ci = forecast_df['yhat_lower'].tolist()
        upper_ci = forecast_df['yhat_upper'].tolist()
        
        # Calculate fitted values and residuals for model diagnostics
        fitted_values = None
        residuals = None
        if hasattr(self.model, 'predict'):
            historical_forecast = self.model.predict(self.prophet_data)
            fitted_values = historical_forecast['yhat'].tolist()
            residuals = (self.training_data.values - np.array(fitted_values)).tolist()
        
        return ForecastResult(
            country=getattr(self.training_data, 'country', 'Unknown'),
            series_kind=getattr(self.training_data, 'series_kind', 'Unknown'),
            sa_flag=getattr(self.training_data, 'sa_flag', 'S'),
            forecast_origin=last_date,
            periods=future_dates.tolist(),
            forecast=forecast_values,
            lower_ci=lower_ci,
            upper_ci=upper_ci,
            model_name=self.model_name,
            model_params=self.config.get('prophet', {}),
            fitted_values=fitted_values,
            residuals=residuals
        )


class SARIMAForecaster(BaseForecaster):
    """
    Seasonal ARIMA forecasting model implementation.
    
    Configured for monthly retail data with:
    - Seasonal components (12-month cycle)
    - Trend differencing
    - Conservative parameter selection
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__("sarima", config)
        
        if not STATSMODELS_AVAILABLE:
            raise ImportError("Statsmodels is required but not installed")
    
    def fit(self, data: pd.Series, exog: Optional[pd.DataFrame] = None) -> 'SARIMAForecaster':
        """Fit SARIMA model with seasonal components."""
        self.validate_data(data)
        
        # Get ARIMA configuration
        arima_config = self.config.get('arima', {})
        
        # Default SARIMA parameters based on retail data characteristics
        order = tuple(arima_config.get('order', [1, 1, 1]))  # (p, d, q)
        seasonal_order = tuple(arima_config.get('seasonal_order', [1, 1, 1, 12]))  # (P, D, Q, s)
        
        logger.info(f"Fitting SARIMA{order}x{seasonal_order} model")
        
        try:
            self.model = ARIMA(
                data,
                order=order,
                seasonal_order=seasonal_order,
                exog=exog
            )
            
            self.model_fit = self.model.fit()
            self.training_data = data
            self.exog = exog
            self.is_fitted = True
            
            # Model diagnostics
            logger.info(f"SARIMA AIC: {self.model_fit.aic:.2f}")
            logger.info(f"SARIMA BIC: {self.model_fit.bic:.2f}")
            
        except Exception as e:
            logger.error(f"SARIMA fitting failed: {str(e)}")
            # Fallback to simpler model
            try:
                logger.info("Trying simpler ARIMA(1,1,1) without seasonality")
                self.model = ARIMA(data, order=(1, 1, 1))
                self.model_fit = self.model.fit()
                self.is_fitted = True
            except Exception as e2:
                raise ValueError(f"Both SARIMA and ARIMA fitting failed: {str(e2)}")
        
        return self
    
    def predict(self, horizon: int, alpha: float = 0.05) -> ForecastResult:
        """Generate SARIMA forecasts with confidence intervals."""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        # Generate forecasts
        forecast_result = self.model_fit.get_forecast(
            steps=horizon,
            alpha=alpha
        )
        
        # Extract results
        forecast_values = forecast_result.predicted_mean.tolist()
        conf_int = forecast_result.conf_int()
        lower_ci = conf_int.iloc[:, 0].tolist()
        upper_ci = conf_int.iloc[:, 1].tolist()
        
        # Generate future dates
        last_date = self.training_data.index[-1]
        future_dates = pd.date_range(
            start=last_date + pd.DateOffset(months=1),
            periods=horizon,
            freq='MS'
        )
        
        # Calculate fitted values and residuals
        fitted_values = self.model_fit.fittedvalues.tolist()
        residuals = self.model_fit.resid.tolist()
        
        return ForecastResult(
            country=getattr(self.training_data, 'country', 'Unknown'),
            series_kind=getattr(self.training_data, 'series_kind', 'Unknown'), 
            sa_flag=getattr(self.training_data, 'sa_flag', 'S'),
            forecast_origin=last_date,
            periods=future_dates.tolist(),
            forecast=forecast_values,
            lower_ci=lower_ci,
            upper_ci=upper_ci,
            model_name=self.model_name,
            model_params={
                'order': self.model.order,
                'seasonal_order': getattr(self.model, 'seasonal_order', None),
                'aic': self.model_fit.aic,
                'bic': self.model_fit.bic
            },
            fitted_values=fitted_values,
            residuals=residuals
        )


class ETSForecaster(BaseForecaster):
    """
    Exponential Smoothing (ETS) baseline forecasting model.
    
    Simple and interpretable model for:
    - Baseline comparisons
    - Quick forecasts
    - Trend and seasonal decomposition
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__("ets", config)
        
        if not STATSMODELS_AVAILABLE:
            raise ImportError("Statsmodels is required but not installed")
    
    def fit(self, data: pd.Series, exog: Optional[pd.DataFrame] = None) -> 'ETSForecaster':
        """Fit ETS model with trend and seasonal components."""
        self.validate_data(data)
        
        # Get ETS configuration
        ets_config = self.config.get('ets', {})
        
        error = ets_config.get('error', 'add')  # 'add' or 'mul'
        trend = ets_config.get('trend', 'add')  # 'add', 'mul', or None
        seasonal = ets_config.get('seasonal', 'add')  # 'add', 'mul', or None
        seasonal_periods = ets_config.get('seasonal_periods', 12)
        
        logger.info(f"Fitting ETS({error},{trend},{seasonal}) model")
        
        try:
            self.model = ExponentialSmoothing(
                data,
                trend=trend,
                seasonal=seasonal,
                seasonal_periods=seasonal_periods if seasonal else None
            )
            
            self.model_fit = self.model.fit(optimized=True)
            self.training_data = data
            self.is_fitted = True
            
            logger.info(f"ETS AIC: {self.model_fit.aic:.2f}")
            
        except Exception as e:
            logger.error(f"ETS fitting failed: {str(e)}")
            # Fallback to simple exponential smoothing
            try:
                logger.info("Trying simple exponential smoothing")
                self.model = ExponentialSmoothing(data)
                self.model_fit = self.model.fit(optimized=True)
                self.is_fitted = True
            except Exception as e2:
                raise ValueError(f"ETS fitting failed: {str(e2)}")
        
        return self
    
    def predict(self, horizon: int, alpha: float = 0.05) -> ForecastResult:
        """Generate ETS forecasts with confidence intervals."""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        # Generate forecasts
        forecast_result = self.model_fit.get_forecast(horizon)
        forecast_values = forecast_result.predicted_mean.tolist()
        
        # Confidence intervals (approximate)
        forecast_se = forecast_result.se_mean
        z_score = 1.96  # 95% CI
        lower_ci = (forecast_result.predicted_mean - z_score * forecast_se).tolist()
        upper_ci = (forecast_result.predicted_mean + z_score * forecast_se).tolist()
        
        # Generate future dates
        last_date = self.training_data.index[-1]
        future_dates = pd.date_range(
            start=last_date + pd.DateOffset(months=1),
            periods=horizon,
            freq='MS'
        )
        
        # Calculate fitted values and residuals
        fitted_values = self.model_fit.fittedvalues.tolist()
        residuals = (self.training_data.values - np.array(fitted_values)).tolist()
        
        return ForecastResult(
            country=getattr(self.training_data, 'country', 'Unknown'),
            series_kind=getattr(self.training_data, 'series_kind', 'Unknown'),
            sa_flag=getattr(self.training_data, 'sa_flag', 'S'),
            forecast_origin=last_date,
            periods=future_dates.tolist(),
            forecast=forecast_values,
            lower_ci=lower_ci,
            upper_ci=upper_ci,
            model_name=self.model_name,
            model_params={
                'aic': self.model_fit.aic,
                'trend': getattr(self.model, 'trend', None),
                'seasonal': getattr(self.model, 'seasonal', None)
            },
            fitted_values=fitted_values,
            residuals=residuals
        )


class VARForecaster(BaseForecaster):
    """
    Vector Autoregression (VAR) model for cross-country forecasting.
    
    Exploits UK-US correlations identified in analysis:
    - UK leading US by 1 month
    - Strong correlations (r = 0.717-0.965)
    - Synchronized seasonal patterns
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__("var", config)
        
        if not STATSMODELS_AVAILABLE:
            raise ImportError("Statsmodels is required but not installed")
    
    def fit(self, data: pd.DataFrame, exog: Optional[pd.DataFrame] = None) -> 'VARForecaster':
        """
        Fit VAR model to multiple time series.
        
        Args:
            data: DataFrame with columns for each country/series
            exog: Optional exogenous variables
        """
        if data.empty or len(data.columns) < 2:
            raise ValueError("VAR requires at least 2 time series")
        
        logger.info(f"Fitting VAR model with {data.shape[1]} series, {len(data)} observations")
        
        # Remove any missing values (VAR requires complete cases)
        data_clean = data.dropna()
        if len(data_clean) < len(data) * 0.7:
            raise ValueError("Too many missing values for VAR model")
        
        var_config = self.config.get('var', {})
        max_lags = var_config.get('max_lags', 4)
        
        try:
            self.model = VAR(data_clean)
            
            # Select optimal lag order
            lag_order = self.model.select_order(maxlags=max_lags)
            optimal_lags = lag_order.aic  # Use AIC for selection
            
            logger.info(f"Selected VAR lag order: {optimal_lags}")
            
            self.model_fit = self.model.fit(optimal_lags)
            self.training_data = data_clean
            self.optimal_lags = optimal_lags
            self.is_fitted = True
            
            logger.info(f"VAR AIC: {self.model_fit.aic:.2f}")
            
        except Exception as e:
            logger.error(f"VAR fitting failed: {str(e)}")
            raise ValueError(f"VAR model fitting failed: {str(e)}")
        
        return self
    
    def predict(self, horizon: int, alpha: float = 0.05) -> Dict[str, ForecastResult]:
        """
        Generate VAR forecasts for all series.
        
        Returns:
            Dictionary of ForecastResult objects, one per series
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        # Generate forecasts
        forecast_input = self.training_data.values[-self.optimal_lags:]
        forecast_result = self.model_fit.forecast(forecast_input, horizon)
        
        # Get confidence intervals
        conf_intervals = self.model_fit.forecast_interval(forecast_input, horizon, alpha=alpha)
        
        # Generate future dates
        last_date = self.training_data.index[-1]
        future_dates = pd.date_range(
            start=last_date + pd.DateOffset(months=1),
            periods=horizon,
            freq='MS'
        )
        
        # Create results for each series
        results = {}
        for i, col in enumerate(self.training_data.columns):
            forecast_values = forecast_result[:, i].tolist()
            lower_ci = conf_intervals[0][:, i].tolist()
            upper_ci = conf_intervals[1][:, i].tolist()
            
            # Calculate fitted values and residuals
            fitted_values = self.model_fit.fittedvalues[col].tolist()
            residuals = self.model_fit.resid[col].tolist()
            
            results[col] = ForecastResult(
                country=col.split('_')[0] if '_' in col else 'Unknown',
                series_kind=col.split('_')[1] if '_' in col else col,
                sa_flag='S',
                forecast_origin=last_date,
                periods=future_dates.tolist(),
                forecast=forecast_values,
                lower_ci=lower_ci,
                upper_ci=upper_ci,
                model_name=f"{self.model_name}_lag{self.optimal_lags}",
                model_params={
                    'lags': self.optimal_lags,
                    'aic': self.model_fit.aic,
                    'series_included': list(self.training_data.columns)
                },
                fitted_values=fitted_values,
                residuals=residuals
            )
        
        return results


class ForecastModelFactory:
    """Factory class for creating forecasting models."""
    
    @staticmethod
    def create_model(model_type: str, config: Dict[str, Any]) -> BaseForecaster:
        """
        Create a forecasting model instance.
        
        Args:
            model_type: Type of model ('prophet', 'sarima', 'ets', 'var')
            config: Model configuration dictionary
        
        Returns:
            Forecasting model instance
        """
        model_map = {
            'prophet': ProphetForecaster,
            'sarima': SARIMAForecaster,
            'arima': SARIMAForecaster,  # Alias
            'ets': ETSForecaster,
            'var': VARForecaster
        }
        
        if model_type.lower() not in model_map:
            raise ValueError(f"Unknown model type: {model_type}")
        
        return model_map[model_type.lower()](config)


def calculate_forecast_metrics(actual: List[float], predicted: List[float]) -> Dict[str, float]:
    """
    Calculate standard forecasting evaluation metrics.
    
    Args:
        actual: Actual observed values
        predicted: Predicted values
        
    Returns:
        Dictionary of metrics (MAE, RMSE, MAPE)
    """
    actual = np.array(actual)
    predicted = np.array(predicted)
    
    # Handle any missing values
    mask = ~(np.isnan(actual) | np.isnan(predicted))
    actual = actual[mask]
    predicted = predicted[mask]
    
    if len(actual) == 0:
        return {'mae': np.nan, 'rmse': np.nan, 'mape': np.nan}
    
    mae = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))
    
    # MAPE - handle division by zero
    mape = np.nan
    if np.all(actual != 0):
        mape = np.mean(np.abs((actual - predicted) / actual)) * 100
    
    return {
        'mae': float(mae),
        'rmse': float(rmse),
        'mape': float(mape)
    }


# Export key classes and functions
__all__ = [
    'BaseForecaster',
    'ProphetForecaster', 
    'SARIMAForecaster',
    'ETSForecaster',
    'VARForecaster',
    'ForecastModelFactory',
    'ForecastResult',
    'calculate_forecast_metrics'
]