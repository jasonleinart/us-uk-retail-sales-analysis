# Forecasting Methods for AI Business Intelligence Assistant

## Overview

Forecasting plays a critical role in the AI Business Intelligence Assistant project by enabling accurate predictions of key business metrics such as sales, demand, and customer behavior. These forecasts inform strategic decision-making, resource allocation, and operational planning by providing insights into future trends and potential risks. By leveraging advanced forecasting methods, the assistant can deliver timely and actionable insights that drive business growth and efficiency.

## Data Preparation

Effective forecasting begins with thorough data preparation, which includes:

- **Data Cleaning:** Removing missing values, outliers, and inconsistencies to ensure data quality.
- **Data Harmonization:** Aligning data from multiple sources and formats into a consistent structure.
- **Feature Engineering:** Creating relevant time-based features (e.g., day of week, holidays, promotions) and aggregating data at appropriate time intervals to enhance model performance.

Properly prepared data ensures that forecasting models can learn meaningful patterns and produce reliable predictions.

## Primary Forecasting Approaches

### Prophet

Prophet is a decomposable time series forecasting model developed by Facebook. It models time series data as a combination of trend, seasonality, and holiday effects:

- **Seasonalities:** Captures multiple seasonal patterns such as daily, weekly, and yearly cycles using Fourier series.
- **Holiday Effects:** Incorporates user-specified holidays and special events that can cause irregular spikes or drops.
- **Strengths:** Robust to missing data and outliers, easy to tune, interpretable components.
- **Weaknesses:** Assumes additive seasonality and trend which may not fit all data types; less effective with highly volatile or non-linear patterns.

Prophet is well-suited for business data with strong seasonality and known calendar effects.

### ARIMA/ETS

ARIMA (AutoRegressive Integrated Moving Average) and ETS (Error, Trend, Seasonality) are classical statistical forecasting methods:

- **ARIMA:** Models autocorrelations and requires differencing to achieve stationarity. Suitable for data with trends and no strong seasonal patterns or where seasonality can be differenced out.
- **ETS:** Models error, trend, and seasonal components explicitly using exponential smoothing. Handles additive or multiplicative seasonality and trends.
- **When to Prefer:** Use ARIMA/ETS when data exhibit linear trends and seasonality, and when interpretability of model components is important. These methods are effective for short-term forecasting and smaller datasets.

Both methods require careful parameter tuning and diagnostics to ensure model adequacy.

## Model Selection Criteria

Choosing the appropriate forecasting model depends on:

- **Data Characteristics:** Presence and type of seasonality, trend, data volume, and missing values.
- **Performance Metrics:** Backtesting error metrics such as Mean Absolute Percentage Error (MAPE), Root Mean Squared Error (RMSE), and Mean Absolute Error (MAE).
- **Computational Efficiency:** Model training and prediction speed, especially for large-scale deployments.
- **Interpretability:** Need for explainable components to support business insights.

A systematic model selection process using cross-validation and error analysis ensures the best fit for the specific forecasting task.

## Evaluation Metrics

Forecast accuracy is assessed using:

- **MAPE:** Measures average absolute percentage error, useful for interpretability but sensitive to zero values.
- **RMSE:** Penalizes large errors more heavily, providing insight into forecast variance.
- **MAE:** Average absolute error, robust to outliers.
- **Cross-Validation:** Time series cross-validation techniques such as rolling-origin evaluation help estimate out-of-sample performance and model stability.

These metrics guide model tuning and comparison.

## Backtesting Protocol

To validate forecasting models, a rigorous backtesting protocol is employed:

- **Rolling-Origin Evaluation:** Repeatedly train models on expanding windows of data and test on subsequent periods to simulate real-world forecasting conditions.
- **Train/Test Split Length:** Typically, a minimum of 70% training data with the remaining 30% for testing, adjusted based on data availability.
- **Consistency Requirements:** Ensure that model performance is stable across different time horizons and data segments to avoid overfitting.

This protocol provides confidence in the model’s predictive capabilities.

## Anomaly Detection Integration

Forecast residuals—the differences between observed and predicted values—are leveraged for anomaly detection:

- Significant deviations from forecasted values can indicate unusual events such as market disruptions, data errors, or emerging trends.
- Integrating anomaly detection with forecasting enables proactive identification of outliers and supports timely business interventions.

This synergy enhances the assistant’s ability to provide comprehensive insights.

## Output & Visualization

Forecast results are presented with clear and informative visualizations:

- **Forecast Bands:** Display prediction intervals (e.g., 80% and 95% confidence) around point forecasts to communicate uncertainty.
- **Confidence Intervals:** Highlight the range within which future observations are expected to fall.
- **Dashboard Presentation:** Interactive charts with drill-down capabilities, trend decomposition views, and anomaly flags facilitate user understanding and exploration.

Effective visualization ensures that forecasts translate into actionable business intelligence.

## Data-Driven Model Selection for UK vs US Retail Data

### Dataset Characteristics Analysis

Based on comprehensive EDA and correlation analysis of the UK vs US retail dataset, we have identified key characteristics that inform our forecasting technique selection:

**Data Profile:**
- **Time Series Length**: 15-18 months (limited historical data)
- **Frequency**: Monthly data
- **Seasonality**: Clear monthly seasonal patterns identified
- **Trend**: UK shows 3.41% growth, US shows 1.86% growth
- **Volatility**: US exhibits higher MoM volatility than UK
- **Cross-Country Correlation**: Very strong correlations (r = 0.965 for 6-month rolling)
- **UK Leading Pattern**: UK leads US by 1 month (optimal lag, r = 0.828)
- **Missing Values**: Limited due to short history (24 YoY missing values)
- **Outliers**: 3 detected using consensus method (6.06% of data)

### Recommended Forecasting Techniques

#### 1. Prophet (PRIMARY RECOMMENDATION)

**Justification:**
- **Strength with Limited Data**: Prophet performs well with short time series (15+ observations)
- **Seasonal Pattern Handling**: Excellent at capturing monthly seasonality detected in both UK and US data
- **Robust to Missing Data**: Handles missing YoY values gracefully
- **Outlier Resilience**: Built-in outlier handling for the 3 detected anomalies
- **Interpretable Components**: Provides clear trend and seasonal decomposition for business insights
- **Holiday Effects**: Can incorporate UK/US specific retail calendar events

**Configuration for Our Data:**
```yaml
prophet:
  yearly_seasonality: true  # Monthly patterns observed
  weekly_seasonality: false  # Not applicable for monthly data
  daily_seasonality: false   # Not applicable for monthly data
  changepoint_prior_scale: 0.05  # Conservative change detection
  seasonality_prior_scale: 10.0  # Strong seasonal patterns observed
  holidays_prior_scale: 10.0     # Retail calendar effects
  mcmc_samples: 0  # No MCMC for speed
```

#### 2. Vector Autoregression (VAR) - MULTIVARIATE ENHANCEMENT

**Justification:**
- **Cross-Country Correlation**: Strong correlations (r = 0.717-0.965) support joint modeling
- **UK Leading Pattern**: 1-month lead relationship can be exploited for forecasting
- **Granger Causality**: UK volume index as predictor for US sales value
- **Synchronized Patterns**: Both series show similar seasonal and trend behaviors

**Implementation Approach:**
```python
# VAR(p) model with cross-country dependencies
# UK volume_index(t) → US sales_value(t+1)
# Include seasonal dummies for monthly effects
```

#### 3. ARIMA (SECONDARY RECOMMENDATION)

**Justification:**
- **Trend Components**: Both series show clear trends (UK: 3.41%, US: 1.86%)
- **Seasonal ARIMA**: Can handle monthly seasonality with SARIMA
- **Limited Data Efficiency**: ARIMA can work with shorter series
- **Statistical Rigor**: Provides well-established statistical framework

**Recommended Configuration:**
```yaml
arima:
  order: [1,1,1]        # AR(1), I(1), MA(1) - conservative
  seasonal_order: [1,1,1,12]  # Seasonal component for monthly data
  information_criterion: 'aic'  # Model selection
  max_iterations: 50
```

#### 4. ETS (Exponential Smoothing) - BASELINE MODEL

**Justification:**
- **Simple Baseline**: Good starting point for comparison
- **Seasonal Handling**: Can model monthly seasonality
- **Fast Training**: Efficient for limited data
- **Interpretable**: Clear trend and seasonal components

**Configuration:**
```yaml
ets:
  error: 'A'      # Additive errors (stable volatility)
  trend: 'A'      # Additive trend (linear growth observed)
  seasonal: 'A'   # Additive seasonality (consistent monthly patterns)
  seasonal_periods: 12  # Monthly seasonality
```

### Model Selection Strategy

#### Phase 1: Individual Country Models
1. **Prophet** for each country (UK, US) independently
2. **SARIMA** for each country with seasonal components
3. **ETS** as baseline for each country

#### Phase 2: Cross-Country Enhancement
1. **VAR Model** exploiting UK→US leading relationship
2. **Prophet with UK exogenous** - UK data as regressor for US forecasts
3. **Ensemble Methods** combining individual and joint predictions

### Evaluation Framework

#### Primary Metrics
- **MAPE**: Mean Absolute Percentage Error (interpretable)
- **RMSE**: Root Mean Squared Error (penalizes large errors)
- **MAE**: Mean Absolute Error (robust to outliers)
- **Coverage**: % of actuals within prediction intervals

#### Cross-Validation Protocol
- **Rolling Origin**: 3 folds with expanding window
- **Minimum Training**: 12 months (ensuring seasonal coverage)
- **Forecast Horizon**: 1, 3, 6 months
- **Walk-Forward Validation**: Simulates real-world forecasting

#### Model Selection Criteria
1. **Primary**: MAPE < 5% (retail industry benchmark)
2. **Secondary**: RMSE minimization
3. **Coverage**: 90-95% for 95% confidence intervals
4. **Stability**: Consistent performance across validation folds
5. **Economic Interpretability**: Reasonable trend and seasonal components

### Implementation Priorities

#### Immediate (Week 1)
1. **Prophet Implementation**: Both countries, individual models
2. **SARIMA Baseline**: For comparison
3. **Backtesting Framework**: Rolling origin validation

#### Near-term (Week 2)
1. **VAR Model**: Cross-country relationships
2. **Ensemble Methods**: Weighted combination
3. **Hyperparameter Tuning**: Grid search optimization

#### Future Enhancements
1. **External Variables**: Economic indicators, holiday effects
2. **Machine Learning**: Random Forest, XGBoost for non-linear patterns
3. **Deep Learning**: LSTM only if data volume increases significantly
4. **Real-time Updates**: Model retraining with new data

### Data Preparation Requirements

#### For Prophet
- Use `fact_retail_harmonized_flag_only.parquet` (outlier-flagged data)
- No additional preprocessing required
- Handle missing values with Prophet's built-in interpolation

#### For VAR
- Align UK and US series on common time periods
- Include seasonal dummy variables
- Scale variables if magnitude differences are significant

#### For ARIMA/ETS
- Ensure stationarity (differencing if needed)
- Handle seasonality with explicit seasonal components
- Address outliers using flagged data approach

### Success Criteria

1. **Accuracy**: MAPE < 5% on out-of-sample tests
2. **Reliability**: Coverage within 5% of nominal confidence level
3. **Interpretability**: Clear business insights from model components
4. **Robustness**: Stable performance across different time periods
5. **Cross-Country Value**: VAR model shows improvement over individual models

### Risk Mitigation

#### Limited Data Risk
- Start with simple models (ETS, ARIMA)
- Use Prophet's strength with limited data
- Implement ensemble methods for robustness

#### Overfitting Risk
- Conservative hyperparameter choices
- Regularization in complex models
- Walk-forward validation

#### Correlation Breakdown Risk
- Monitor rolling correlations
- Implement model switching if relationships change
- Maintain individual country models as fallback

This data-driven approach ensures that our forecasting techniques are optimally matched to the specific characteristics of UK vs US retail data, leveraging the strong cross-country relationships while maintaining robustness to the limited historical data available.
