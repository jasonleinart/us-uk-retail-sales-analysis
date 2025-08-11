# Forecasting Instructions

## Scope
These instructions apply to all scripts located in the `/forecasting` directory. The scripts handle model training, evaluation, and generation of forecasts specifically for UK and US retail data.

## General Rules
- All code must include clear and comprehensive docstrings following standard conventions.
- Use type hints for all function signatures to improve readability and maintainability.
- Design code in a modular fashion, breaking down functionality into reusable components.
- Parameters should be configurable via external configuration files or parameters, avoiding hard-coded values.
- Implement consistent logging throughout scripts using a standardized logging format.
- Ensure reproducibility by setting and documenting random seeds wherever randomness is involved.

## Modeling Guidelines
- Allowed forecasting approaches include Prophet and ARIMA/ETS models.
- Models must account for seasonal and trend components inherent in the retail data.
- Include relevant features such as lag variables and rolling statistics to improve model accuracy.
- Parameter tuning should be performed systematically, preferably via grid search or cross-validation methods, and documented.

## Evaluation Guidelines
- Use train/test splits to evaluate model performance.
- Implement rolling-origin cross-validation to assess model stability over time.
- Evaluate models using metrics such as Mean Absolute Percentage Error (MAPE), Root Mean Squared Error (RMSE), and Mean Absolute Error (MAE).
- Compare models based on these metrics and select the best performing one for final forecasts.

## Forecast Output Standards
- Forecast results must be output as DataFrames with the following columns: `date`, `forecast`, `lower_ci`, and `upper_ci`.
- Confidence intervals should be calculated and included to express uncertainty in forecasts.
- Save all forecast outputs to the `/data/processed/forecasts` directory in a versioned manner to maintain historical records.

## Anomaly Detection Integration
- Use residuals from forecasting models to detect anomalies in the data.
- Set appropriate thresholds for residuals to flag potential anomalies.
- Implement a protocol to flag and document anomalies for further review.

## Testing Requirements
- Develop unit tests covering individual model functions to ensure correctness.
- Create integration tests to validate the end-to-end forecasting pipeline.
- Include reproducibility checks to verify consistent results across runs.

## Security & Integrity
- Raw data files must never be overwritten; always work on copies or processed versions.
- All saved outputs, including forecasts and model artifacts, must be versioned to maintain traceability.
- Document all model parameters and configurations in the metadata of saved outputs to ensure transparency and reproducibility.
