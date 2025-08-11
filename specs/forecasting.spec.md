# Feature: Forecasting

## Problem Statement
Stakeholders need forward-looking signals (with uncertainty) for UK and US retail series to support planning and comparative analysis. Current work stops at historical trends; there is no standardized, reproducible forecasting layer with evaluation, backtesting, or anomaly-aware residual analysis.

## Scope
Provide a modular forecasting layer that:
- Trains time-series models on harmonized monthly data.
- Produces point forecasts and confidence intervals for a configurable horizon.
- Implements rigorous backtesting with rolling-origin evaluation and comparable metrics.
- Emits residuals for anomaly detection and downstream insights.
- Is configurable, reproducible, and observable.

## Inputs
- `/data/processed/harmonized/fact_retail_harmonized.parquet`
  - Required fields: `country, series_kind, sa_flag, period, value_rebased` (or `value_native` per config)
- `/configs/config.yaml`
  - `forecasting.model`, `forecasting.horizon_months`, `forecasting.cv`, `forecasting.alpha`, `forecasting.use_rebased`, etc.
- Optional exogenous series (future enhancement) referenced in config.

## Outputs
- Forecast table: `/data/processed/forecasts/fact_retail_forecast.parquet`
  - Columns: `country, series_kind, sa_flag, forecast_origin, period, forecast, lower_ci, upper_ci, model_name, model_params, backtest_fold, metrics_json, build_ts`
- Residuals table (optional explicit file or derivable): `/data/processed/forecasts/fact_retail_residuals.parquet`
  - Columns: `country, series_kind, sa_flag, period, actual, fitted, residual, z_score, model_name, build_ts`
- Backtest report (per run): `/data/processed/forecasts/backtest_report.parquet|json`
- Logs: structured logs for training/evaluation.

## Implementation Requirements

### Core Components
- [ ] **Model Wrappers** (`/forecasting/models.py`)
  - Implement `fit(X, y, config) -> ModelArtifact` and `predict(horizon) -> ForecastDF`
  - Supported models:
    - `prophet` (trend + yearly seasonality; holiday support optional)
    - `arima`/`auto_arima` (statsmodels or pmdarima)
    - `ets` (statsmodels)
  - Common interface; capture params in `model_params`.

- [ ] **Backtesting** (`/forecasting/backtest.py`)
  - Rolling-origin evaluation with step size = 1 month
  - Metrics: `MAPE`, `RMSE`, `MAE`
  - Persist per-fold metrics and aggregate summary
  - Optionally save fitted values for residual analysis

- [ ] **Model Selection** (`/forecasting/select.py`)
  - Train candidate models per `(country, series_kind, sa_flag)` slice
  - Compare by primary metric (configurable, default `MAPE`)
  - Tie-breakers: lower `RMSE`, then model simplicity
  - Return best `model_name` and params

- [ ] **Forecaster CLI** (`/scripts/run_forecasts.py`)
  - Arguments: `--country [UK|US|both] --series-kind [value_index|volume_index|sales_value|all] --sa [S|N] --since 2015-01 --horizon 6 --model auto`
  - Modes: `--train-eval` (backtest only), `--forecast` (produce future horizon), `--both`
  - Exit codes: `0` success; `2` validation error; `3` data missing; `4` config error

- [ ] **Residuals & Anomaly Hook** (`/forecasting/residuals.py`)
  - Compute residuals on holdout / fitted period
  - Standardize residuals; compute `z_score`
  - Emit table for anomaly module consumption

### Configuration
- `forecasting`:
  - `use_rebased: true|false`
  - `horizon_months: 6|12`
  - `alpha: 0.05` (for ~95% intervals)
  - `cv.folds: 3` (rolling windows)
  - `models.enabled: [prophet, arima, ets]`
  - `prophet: { yearly_seasonality: 'auto', changepoint_prior_scale: 0.05, holidays: [] }`
  - `arima: { seasonal: false, d: 'auto', D: 0, max_p: 3, max_q: 3 }`
  - `ets: { error: 'A', trend: 'A', seasonal: 'N' }`
  - `series.filter: { countries: ['UK','US'], sa_flag: 'S', kinds: ['value_index','sales_value'] }`

### Modeling Standards
- Use **monthly** frequency; ensure continuous index (no gaps in training segment).
- Train on **seasonally adjusted** series by default; document when NSA is used.
- Prefer `value_rebased` when enabled; otherwise use `value_native` consistently.
- For Prophet:
  - Use additive components unless diagnostics indicate multiplicative.
  - Disable weekly/daily seasonality; yearly only.
- For ARIMA/ETS:
  - Use information criteria (AIC/BIC) and diagnostics to avoid overfitting.
  - Enforce invertible and stationary constraints when relevant.

### Backtesting Protocol
- Define `origin_start` and `folds` from config.
- For each fold:
  - Train up to `t_origin`
  - Forecast `h` months ahead (horizon)
  - Compare against actuals; record metrics
- Aggregate metrics across folds; write summary row per slice.

### Evaluation & Reporting
- Primary metric: **MAPE** (where values > 0).
- Secondary: **RMSE**, **MAE**.
- Include coverage metric: `% of actuals within [lower_ci, upper_ci]`.
- Include calibration plots (optional saved PNGs in `/docs/artifacts/forecasting/`).
- Persist `metrics_json` inside forecast output for traceability.

### Output Standards
- Forecast DataFrame must include:
  - `forecast_origin` (first day of origin month)
  - `period` (forecasted month as `YYYY-MM-01`)
  - `forecast`, `lower_ci`, `upper_ci`
  - `model_name`, `model_params`, `backtest_fold?`, `build_ts`
- Bounds must satisfy `lower_ci ≤ forecast ≤ upper_ci`.

### Validation Criteria
- [ ] Input slice exists with ≥ 36 months of history; otherwise skip with warning.
- [ ] Backtesting completes without NaNs in metrics.
- [ ] Forecast output conforms to `/docs/schema.md#31-forecast-outputs-fact_retail_forecast`.
- [ ] Coverage within 80–98% for nominal 95% intervals (tunable; investigate otherwise).
- [ ] CLI exits with code 0 on success; artifacts written to expected paths.

### Edge Cases
- Series with long flat segments or zeros → use MAE instead of MAPE for selection.
- Structural breaks (COVID-like) → log note; allow changepoint flexibility in Prophet.
- Partial latest month → exclude from training; mark as `partial_month` upstream.
- Missing months → impute **only for modeling windows** if required; log imputation method.

### Testing Requirements
- Unit tests for each model wrapper (`fit/predict`), interval construction, and parameter serialization.
- Backtest reproducibility with fixed seeds and deterministic slices.
- Golden tests on tiny synthetic series to validate metrics.
- Contract tests to verify forecast schema.
- CLI integration test that runs `--train-eval` on fixtures.

### Security & Integrity
- Never write to `/data/raw/**`.
- Save outputs atomically with `build_ts`.
- Log model/params used; redactions not required (no secrets in models).

## Handoff Checklist
- [ ] Config defaults set and documented.
- [ ] Sample backtest + forecast artifacts present under `/data/processed/forecasts`.
- [ ] CI passing with coverage ≥ 85% for forecasting modules.
- [ ] README updated with CLI usage and interpretation notes.
- [ ] Implementation ready for assignment.
