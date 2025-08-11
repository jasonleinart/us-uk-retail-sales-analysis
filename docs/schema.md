

# Data Schema — AI Business Intelligence Assistant (UK vs US Retail)

This document defines the **data contracts** for raw, processed, forecast, anomaly, and LLM log tables. These schemas are authoritative: downstream code must treat them as contracts. Any change requires a PR with a migration note.

---

## 1) Raw Layer (Immutable)

### 1.1 UK ONS Retail Sales — Raw (`raw_uk_ons`)
**Path:** `/data/raw/uk-retail-sales/*.csv`  
**Grain:** One row per *series* per *month* (as delivered by ONS).  
**Primary Key (logical):** `(series_id, period)`  

| Column           | Type      | Required | Description                                                                 |
|------------------|-----------|----------|-----------------------------------------------------------------------------|
| `source_file`    | string    | yes      | Filename the row came from (provenance).                                   |
| `series_id`      | string    | yes      | ONS series code (e.g., value index SA, volume index SA, by category).      |
| `series_name`    | string    | yes      | Human-readable series label from ONS metadata.                             |
| `period`         | date (YM) | yes      | First day of month (`YYYY-MM-01`).                                         |
| `value`          | float     | yes      | Reported index/value for the series.                                       |
| `sa_flag`        | string    | yes      | Seasonal adjustment indicator: `S` (seasonally adjusted) or `N` (NSA).     |
| `unit`           | string    | yes      | Unit or index base (e.g., `Index=2019=100`, `£m`).                         |
| `category_code`  | string    | no       | ONS category code where applicable.                                        |
| `category_name`  | string    | no       | Category label.                                                             |
| `download_ts`    | datetime  | yes      | Ingestion timestamp (UTC).                                                 |
| `checksum`       | string    | yes      | File checksum recorded at ingestion.                                       |

**Constraints**
- `period` normalized to first day of month.
- `sa_flag ∈ {S, N}`.
- No duplicates for `(series_id, period)` within a single `source_file`.

---

### 1.2 US Census MRTS — Raw (`raw_us_mrts`)
**Path:** `/data/raw/us-retail-trade/*.json` (or CSV snapshot)  
**Grain:** One row per *series* per *month* (as returned by API).  
**Primary Key (logical):** `(series_id, period)`  

| Column           | Type      | Required | Description                                                                |
|------------------|-----------|----------|----------------------------------------------------------------------------|
| `source_file`    | string    | yes      | Filename or synthesized name for API capture.                             |
| `series_id`      | string    | yes      | Census series identifier (e.g., `MRTS_SM_SA_TOT`—sales, SA, total).       |
| `series_name`    | string    | yes      | Human-readable series label.                                               |
| `period`         | date (YM) | yes      | First day of month (`YYYY-MM-01`).                                         |
| `value`          | float     | yes      | Reported value (e.g., USD millions).                                       |
| `sa_flag`        | string    | yes      | Seasonal adjustment indicator: `S` or `N`.                                 |
| `unit`           | string    | yes      | Unit (e.g., `USD_millions`).                                               |
| `category_code`  | string    | no       | NAICS aggregate code (e.g., `44X72` for retail & food services total).     |
| `category_name`  | string    | no       | Category label.                                                             |
| `download_ts`    | datetime  | yes      | Ingestion timestamp (UTC).                                                 |
| `api_params`     | string    | yes      | JSON-serialized params used in the API call.                               |
| `checksum`       | string    | yes      | Response checksum recorded at ingestion.                                   |

**Constraints**
- `period` normalized to first day of month.
- `sa_flag ∈ {S, N}`.
- No duplicates for `(series_id, period)` within a single `source_file`.

---

## 2) Processed Layer

### 2.1 Harmonized Monthly Table (`fact_retail_harmonized`)
**Path:** `/data/processed/harmonized/*.parquet`  
**Grain:** One row per *country* per *series* per *month*.  
**Primary Key (logical):** `(country, series_kind, sa_flag, period)`  

| Column            | Type      | Required | Description                                                                 |
|-------------------|-----------|----------|-----------------------------------------------------------------------------|
| `country`         | string    | yes      | `UK` or `US`.                                                               |
| `period`          | date (YM) | yes      | First day of month.                                                         |
| `series_kind`     | string    | yes      | Canonical series type: `value_index`, `volume_index`, `sales_value`.        |
| `sa_flag`         | string    | yes      | `S` or `N`.                                                                 |
| `unit`            | string    | yes      | Canonical unit description.                                                 |
| `category_code`   | string    | no       | Harmonized category code (mapped across UK/US where possible).              |
| `category_name`   | string    | no       | Harmonized category label.                                                  |
| `value_native`    | float     | yes      | Original numeric (index or value) in native definition.                     |
| `value_rebased`   | float     | no       | Rebased index/value with common base = 100 at `config.rebase_period`.       |
| `mom_pct`         | float     | no       | Month-over-month percent change.                                            |
| `yoy_pct`         | float     | no       | Year-over-year percent change.                                              |
| `rolling_3m`      | float     | no       | 3-month rolling average (native units).                                     |
| `rolling_6m`      | float     | no       | 6-month rolling average.                                                    |
| `rolling_12m`     | float     | no       | 12-month rolling average.                                                   |
| `source_series_id`| string    | yes      | Upstream series identifier (ONS or Census).                                 |
| `source_name`     | string    | no       | Upstream human-readable label.                                              |
| `data_quality`    | string    | no       | Flags (e.g., `missing`, `imputed`, `partial_month`).                        |
| `build_ts`        | datetime  | yes      | Processing timestamp (UTC).                                                 |

**Constraints**
- `sa_flag ∈ {S, N}`.
- `country ∈ {UK, US}`.
- If `yoy_pct` present, there must exist a value 12 months prior.

**Indexes (recommended)**
- `(country, series_kind, sa_flag, period)`
- `(category_code, period)`

---

## 3) Forecast Layer

### 3.1 Forecast Outputs (`fact_retail_forecast`)
**Path:** `/data/processed/forecasts/*.parquet`  
**Grain:** One row per *country* per *series* per *forecast month*.  
**Primary Key (logical):** `(country, series_kind, sa_flag, forecast_origin, period)`  

| Column             | Type      | Required | Description                                                                |
|--------------------|-----------|----------|----------------------------------------------------------------------------|
| `country`          | string    | yes      | `UK` or `US`.                                                              |
| `series_kind`      | string    | yes      | `value_index`, `volume_index`, `sales_value`.                              |
| `sa_flag`          | string    | yes      | `S` or `N`.                                                                |
| `forecast_origin`  | date (YM) | yes      | Month when the model was fit (origin of forecast).                         |
| `period`           | date (YM) | yes      | Forecasted month.                                                          |
| `forecast`         | float     | yes      | Point forecast (rebased or native per config).                             |
| `lower_ci`         | float     | yes      | Lower bound of confidence interval.                                        |
| `upper_ci`         | float     | yes      | Upper bound of confidence interval.                                        |
| `model_name`       | string    | yes      | e.g., `prophet`, `arima(1,1,1)`, `ets(M,A,M)`.                             |
| `model_params`     | string    | no       | JSON-serialized parameters.                                                |
| `backtest_fold`    | int       | no       | Fold number if generated during CV/backtest.                               |
| `metrics_json`     | string    | no       | JSON (MAPE/RMSE/MAE on validation).                                        |
| `build_ts`         | datetime  | yes      | Generation timestamp (UTC).                                                |

**Constraints**
- `lower_ci ≤ forecast ≤ upper_ci`.
- A corresponding history exists in `fact_retail_harmonized` up to `forecast_origin`.

---

## 4) Anomaly Layer

### 4.1 Residual/Rule-Based Anomalies (`dim_retail_anomalies`)
**Path:** `/data/processed/anomalies/*.parquet`  
**Grain:** One row per *country* per *series* per *month* flagged as anomalous.  
**Primary Key (logical):** `(country, series_kind, sa_flag, period, rule_id)`  

| Column            | Type      | Required | Description                                                                |
|-------------------|-----------|----------|----------------------------------------------------------------------------|
| `country`         | string    | yes      | `UK` or `US`.                                                              |
| `series_kind`     | string    | yes      | As above.                                                                  |
| `sa_flag`         | string    | yes      | `S` or `N`.                                                                |
| `period`          | date (YM) | yes      | Month flagged.                                                             |
| `rule_id`         | string    | yes      | Identifier for rule (e.g., `residual_z>3`, `mom_jump>p95`).                |
| `residual`        | float     | no       | Model residual if residual-based.                                          |
| `z_score`         | float     | no       | Standardized residual.                                                     |
| `mom_pct`         | float     | no       | MoM at period (for rule context).                                          |
| `yoy_pct`         | float     | no       | YoY at period.                                                             |
| `notes`           | string    | no       | Free-text explanation.                                                     |
| `build_ts`        | datetime  | yes      | Timestamp of detection (UTC).                                              |

---

## 5) LLM Logs

### 5.1 LLM Prompts/Responses (`fact_llm_logs`)
**Path:** `/data/processed/llm_logs/*.parquet`  
**Grain:** One row per LLM request/response pair.  
**Primary Key (logical):** `request_id`  

| Column           | Type     | Required | Description                                                                |
|------------------|----------|----------|----------------------------------------------------------------------------|
| `request_id`     | string   | yes      | UUID for the request.                                                      |
| `mode`           | string   | yes      | `planning`, `analytics`, `forecasting`, `insights`, etc.                   |
| `prompt`         | string   | yes      | Redacted prompt text (no secrets/PII).                                     |
| `response`       | string   | yes      | Model response text (redacted).                                            |
| `provider`       | string   | yes      | `openai`, `anthropic`, etc.                                                |
| `model`          | string   | yes      | Model identifier.                                                           |
| `params_json`    | string   | no       | JSON of temperature, max tokens, etc.                                      |
| `context_ref`    | string   | no       | Reference to data slice (e.g., `country=UK, period=2025-05`).              |
| `created_ts`     | datetime | yes      | Request timestamp (UTC).                                                    |

---

## 6) Coding Contracts & Types

- **Date Type (`date (YM)`):** Represented as `datetime.date` with day fixed to `01`; serialize to ISO `YYYY-MM-01`.
- **Booleans:** Use explicit `true/false` where relevant; avoid implicit 0/1 unless required by external schema.
- **JSON Columns:** Must be valid JSON strings; consumers should `json.loads` before use.

**Nullability Rules**
- Required columns must not be null.
- Optional columns may be null but must still exist in schema.

---

## 7) Versioning & Migrations
- Any schema change requires:
  1. Update to this file with a new **Changelog** entry.
  2. A migration script in `/scripts/migrations/` that upgrades existing processed data.
  3. Bump a `schema_version` value in `/configs/config.yaml`.

**Changelog**
- `v1.0.0` — Initial schemas defined for raw, processed, forecasts, anomalies, and LLM logs.

---

## 8) Validation
Use **pandera** (preferred) or **pydantic** to encode these schemas for runtime checks in:
- Post-ingestion validation  
- Post-processing harmonization  
- Pre-forecasting checks  
- Post-forecast output checks

Fail fast on:
- Unknown columns
- Missing required columns
- Invalid dtypes or domain violations (e.g., `sa_flag` not in `{S,N}`)