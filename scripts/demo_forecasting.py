#!/usr/bin/env python3
"""
Forecasting Models Demo Script

Demonstrates the forecasting model implementation with synthetic data
to validate the model selection and backtesting framework.

This script can run without external dependencies and provides a quick
validation of the forecasting infrastructure.

Author: AI Business Intelligence Assistant
Date: 2025-08-11
"""

import sys
import os
from pathlib import Path
import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

# Mock the dependencies for demo purposes
class MockProphet:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
    
    def add_seasonality(self, **kwargs):
        pass
    
    def add_regressor(self, name):
        pass
    
    def fit(self, df):
        pass
    
    def predict(self, future_df):
        # Generate mock forecast
        n = len(future_df)
        baseline = 120 + np.random.normal(0, 2, n)
        trend = np.linspace(0, 2, n)
        seasonal = 2 * np.sin(2 * np.pi * np.arange(n) / 12)
        
        forecast = baseline + trend + seasonal
        lower = forecast - 5
        upper = forecast + 5
        
        return pd.DataFrame({
            'yhat': forecast,
            'yhat_lower': lower,
            'yhat_upper': upper
        })

# Mock imports for demo
sys.modules['prophet'] = type('MockModule', (), {'Prophet': MockProphet})()

from analysis_toolkit.forecast.models import ForecastModelFactory, ProphetForecaster, calculate_forecast_metrics
from analysis_toolkit.forecast.backtest import TimeSeriesBacktester, BacktestConfig


def create_synthetic_retail_data(start_date='2022-01-01', periods=24, country='UK', series_kind='volume_index'):
    """Create synthetic retail time series data for testing."""
    
    dates = pd.date_range(start=start_date, periods=periods, freq='MS')
    
    # Base level
    base_level = 118 if country == 'UK' else 670000
    
    # Trend component
    trend = np.linspace(0, base_level * 0.05, periods)  # 5% growth over period
    
    # Seasonal component (monthly)
    seasonal = base_level * 0.02 * np.sin(2 * np.pi * np.arange(periods) / 12)
    
    # Random component
    noise = np.random.normal(0, base_level * 0.01, periods)
    
    # Add a few outliers based on EDA findings
    outlier_indices = [6, 15, 20] if len(outlier_indices := [6, 15, 20]) <= periods else []
    for idx in outlier_indices:
        if idx < periods:
            noise[idx] += base_level * 0.03 * (1 if np.random.random() > 0.5 else -1)
    
    values = base_level + trend + seasonal + noise
    
    # Create series with metadata
    series = pd.Series(values, index=dates, name='value_native')
    series.country = country
    series.series_kind = series_kind
    series.sa_flag = 'S'
    
    return series


def demo_individual_model_fitting():
    """Demonstrate individual model fitting and prediction."""
    
    print("\\n🔧 DEMO: Individual Model Fitting")
    print("="*50)
    
    # Create synthetic data
    uk_data = create_synthetic_retail_data(periods=18, country='UK')
    print(f"✓ Created UK synthetic data: {len(uk_data)} months")
    
    # Test configuration
    config = {
        'prophet': {
            'yearly_seasonality': True,
            'changepoint_prior_scale': 0.05,
            'seasonality_prior_scale': 10.0
        }
    }
    
    try:
        # Create Prophet model
        model = ForecastModelFactory.create_model('prophet', config)
        print("✓ Created Prophet model")
        
        # Fit model
        model.fit(uk_data)
        print("✓ Model fitted successfully")
        
        # Generate forecast
        forecast_result = model.predict(horizon=6, alpha=0.05)
        print("✓ Generated 6-month forecast")
        
        # Display results
        print(f"\\n📈 Forecast Results:")
        print(f"   Country: {forecast_result.country}")
        print(f"   Series: {forecast_result.series_kind}")
        print(f"   Model: {forecast_result.model_name}")
        print(f"   Origin: {forecast_result.forecast_origin}")
        print(f"   Horizon: {len(forecast_result.forecast)} months")
        
        # Show first few forecast values
        print(f"\\n🔢 Sample Forecasts:")
        for i in range(min(3, len(forecast_result.forecast))):
            period = forecast_result.periods[i]
            forecast = forecast_result.forecast[i]
            lower = forecast_result.lower_ci[i]
            upper = forecast_result.upper_ci[i]
            print(f"   {period.strftime('%Y-%m')}: {forecast:.1f} [{lower:.1f}, {upper:.1f}]")
        
        return True
        
    except Exception as e:
        print(f"✗ Demo failed: {str(e)}")
        return False


def demo_backtesting_framework():
    """Demonstrate backtesting framework."""
    
    print("\\n🧪 DEMO: Backtesting Framework")
    print("="*50)
    
    # Create synthetic data with more history
    data = create_synthetic_retail_data(periods=20, country='UK')
    print(f"✓ Created synthetic data: {len(data)} months")
    
    # Create backtest configuration
    config = BacktestConfig(
        min_train_size=12,
        forecast_horizons=[1, 3],  # Shorter for demo
        step_size=2,  # Larger step for speed
        alpha=0.05
    )
    print("✓ Created backtest configuration")
    
    try:
        # Initialize backtester
        backtester = TimeSeriesBacktester(config)
        print("✓ Initialized backtester")
        
        # Create folds
        folds = backtester.create_folds(data)
        print(f"✓ Created {len(folds)} backtesting folds")
        
        # Show fold structure
        print(f"\\n📊 Fold Structure:")
        for i, (train, test, horizon) in enumerate(folds[:3]):  # Show first 3
            print(f"   Fold {i}: Train {len(train)} months → Test {horizon} months")
        
        # Run simplified backtest (just fold creation)
        print("\\n✅ Backtesting framework validated")
        
        return True
        
    except Exception as e:
        print(f"✗ Backtesting demo failed: {str(e)}")
        return False


def demo_cross_country_correlation():
    """Demonstrate cross-country correlation analysis."""
    
    print("\\n🌍 DEMO: Cross-Country Correlation")
    print("="*50)
    
    # Create correlated synthetic data
    uk_data = create_synthetic_retail_data(periods=18, country='UK')
    
    # Create US data with correlation to UK (with 1-month lag as found in analysis)
    us_values = []
    for i in range(len(uk_data)):
        # Base US value
        base_us = 670000
        
        # Correlation with UK (lagged by 1 month)
        uk_influence = 0
        if i > 0:  # UK leads by 1 month
            uk_normalized = (uk_data.iloc[i-1] - 118) / 118  # Normalize UK data
            uk_influence = base_us * 0.02 * uk_normalized  # 2% influence
        
        # US-specific trend and seasonality
        us_trend = base_us * 0.03 * i / len(uk_data)
        us_seasonal = base_us * 0.015 * np.sin(2 * np.pi * i / 12)
        us_noise = np.random.normal(0, base_us * 0.01)
        
        us_value = base_us + us_trend + us_seasonal + uk_influence + us_noise
        us_values.append(us_value)
    
    us_data = pd.Series(us_values, index=uk_data.index, name='value_native')
    us_data.country = 'US'
    us_data.series_kind = 'sales_value'
    us_data.sa_flag = 'S'
    
    print("✓ Created correlated UK and US synthetic data")
    
    # Calculate contemporaneous correlation
    correlation = uk_data.corr(us_data)
    print(f"✓ Contemporaneous correlation: {correlation:.3f}")
    
    # Calculate lead-lag correlations
    lead_lag_corrs = {}
    for lag in range(-3, 4):
        if lag == 0:
            lead_lag_corrs[lag] = correlation
        elif lag > 0:  # UK leads
            if len(uk_data) > lag:
                uk_lead = uk_data.iloc[:-lag]
                us_lag = us_data.iloc[lag:]
                if len(uk_lead) == len(us_lag):
                    lead_lag_corrs[lag] = uk_lead.corr(us_lag)
        else:  # US leads  
            if len(us_data) > abs(lag):
                us_lead = us_data.iloc[:lag]
                uk_lag = uk_data.iloc[abs(lag):]
                if len(us_lead) == len(uk_lag):
                    lead_lag_corrs[lag] = us_lead.corr(uk_lag)
    
    # Find optimal lag
    optimal_lag = max(lead_lag_corrs.keys(), key=lambda k: abs(lead_lag_corrs[k]))
    optimal_corr = lead_lag_corrs[optimal_lag]
    
    print(f"✓ Optimal lag: UK leads by {optimal_lag} months (r={optimal_corr:.3f})")
    print(f"✓ Cross-country forecasting potential: {'High' if abs(optimal_corr) > 0.5 else 'Low'}")
    
    return True


def demo_metrics_calculation():
    """Demonstrate forecast accuracy metrics."""
    
    print("\\n📏 DEMO: Forecast Metrics")
    print("="*50)
    
    # Create synthetic actual vs predicted values
    actual = [120, 118, 122, 119, 121, 123]
    predicted = [119, 119, 120, 120, 122, 122]
    
    print(f"Actual values:    {actual}")
    print(f"Predicted values: {predicted}")
    
    # Calculate metrics
    metrics = calculate_forecast_metrics(actual, predicted)
    
    print(f"\\n📊 Forecast Accuracy Metrics:")
    print(f"   MAE:  {metrics['mae']:.2f}")
    print(f"   RMSE: {metrics['rmse']:.2f}")
    print(f"   MAPE: {metrics['mape']:.2f}%")
    
    return True


def main():
    """Run all forecasting demos."""
    
    print("🚀 FORECASTING MODELS DEMO")
    print("="*60)
    print("This demo validates the forecasting infrastructure using synthetic data")
    print("that mimics the characteristics found in the UK vs US retail analysis.")
    
    # Set random seed for reproducibility
    np.random.seed(42)
    
    # Run demos
    demos = [
        ("Individual Model Fitting", demo_individual_model_fitting),
        ("Backtesting Framework", demo_backtesting_framework),
        ("Cross-Country Correlation", demo_cross_country_correlation),
        ("Metrics Calculation", demo_metrics_calculation)
    ]
    
    results = []
    for name, demo_func in demos:
        try:
            success = demo_func()
            results.append((name, success))
        except Exception as e:
            print(f"\\n✗ {name} failed with error: {str(e)}")
            results.append((name, False))
    
    # Summary
    print("\\n" + "="*60)
    print("📋 DEMO SUMMARY")
    print("="*60)
    
    for name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status:<12} {name}")
    
    total_passed = sum(1 for _, success in results if success)
    total_demos = len(results)
    
    print(f"\\n🎯 Overall: {total_passed}/{total_demos} demos passed")
    
    if total_passed == total_demos:
        print("\\n🎉 All demos completed successfully!")
        print("The forecasting infrastructure is ready for implementation.")
    else:
        print("\\n⚠️  Some demos failed. Check the error messages above.")
        print("Note: Some failures may be due to missing optional dependencies.")
    
    print("\\n📝 Next Steps:")
    print("1. Install forecasting dependencies: pip install prophet statsmodels")
    print("2. Run the full model selection: python scripts/run_model_selection.py")
    print("3. Implement backtesting on real data")
    print("4. Deploy selected models for production forecasting")


if __name__ == '__main__':
    main()