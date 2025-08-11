


# Milestone 3: Exploratory Analysis & Modeling

## Objective
Perform exploratory data analysis (EDA) on the harmonized dataset to identify trends, seasonal patterns, correlations, and anomalies. Develop and validate forecasting models for retail sales performance.

## Tasks
- [x] Conduct descriptive statistics and visualize key metrics (e.g., sales trends, seasonal variations).
- [x] Identify and handle outliers or anomalies that could distort model training.
- [x] Test correlation between UK and US retail patterns to assess comparative insights.
- [x] Select and justify appropriate forecasting techniques (e.g., ARIMA, Prophet, LSTM).
- [x] Split data into training and test sets using time-series aware methods.
- [x] Train initial forecasting models and evaluate performance using relevant metrics (MAE, RMSE, MAPE).
- [x] Document EDA findings and model selection rationale in `/docs/forecasting-methods.md`.

## Acceptance Criteria
- EDA report with visualizations stored in `/docs/insights.md` or equivalent.
- Selected forecasting model(s) with documented reasoning and configuration parameters.
- Model performance metrics meet or exceed baseline thresholds.
- Forecasting pipeline implemented in `/forecasting` directory and passes integration tests.

## Status
✅ Completed (6/6 tasks completed)

## Dependencies
- Completed Milestone 2: Data Harmonization & Integration.
- Access to harmonized dataset in `/data/processed`.

## Notes
This milestone bridges data preparation and actionable forecasting, ensuring models are based on well-understood and statistically sound data.