

# Feature: Data Processing & Harmonization

## Problem Statement
Raw ONS (UK) and MRTS (US) retail datasets differ by units, seasonal adjustment flags, and formats. Without standardized cleaning, harmonization, and feature derivation, downstream forecasting, anomaly detection, dashboarding, and LLM insights will be inconsistent and error‑prone.

## Scope
Transform raw sources into a **single canonical monthly table** with aligned dates, seasonal adjustment, and derived KPIs (MoM, YoY, rebased values, rolling averages). Produce additional feature tables for forecasting and insights.

## Inputs
- `/data/processed/raw_uk_ons.parquet` (from ingestion)
- `/data/processed/raw_us_mrts.parquet` (from ingestion)
- `/configs/config.yaml` (SA preference, rebase period, category mappings)
- `/docs/schema.md` (authoritative contracts)

## Outputs
- **Harmonized fact table:** `/data/processed/harmonized/fact_retail_harmonized.parquet`
- **Feature table for forecasting:** `/data/processed/features/retail_timeseries_features.parquet`
- **Processing log:** `/data/processed/processing_log.parquet` (run_id, row counts, nulls, warnings, duration)

## Implementation Requirements

### Core Components
- [ ] **Cleaner** (`/processing/clean.py`)
  - Validate raw schemas (Pandera).
  - Normalize `period` to `YYYY-MM-01`.
  - Standardize `sa_flag ∈ {S,N}` and propagate from source.
  - Coerce numeric types; drop impossible values (e.g., negative indices/sales) with reason codes.

- [ ] **Harmonizer** (`/processing/harmonize.py`)
  - Union UK and US with canonical columns: `country, period, series_kind, sa_flag, unit, category_code, category_name, value_native, source_series_id, source_name`.
  - Apply **seasonal‑adjusted preference** from config; if unavailable for a series, fall back to NSA and mark `data_quality='NSA_fallback'`.
  - Compute derived metrics:
    - `value_rebased` (base=100 at `config.rebase_period`)
    - `mom_pct`, `yoy_pct`
    - `rolling_3m`, `rolling_6m`, `rolling_12m`
  - Ensure **no duplicate** `(country, series_kind, sa_flag, period)`.

- [ ] **Category Mapper** (`/processing/category_map.py`)
  - Optional mapping between ONS categories and US NAICS aggregates.
  - Store mapping in `/configs/category_map.yaml`.
  - Emit harmonized `category_code/category_name` where possible; otherwise null.

- [ ] **Feature Engineer** (`/processing/features.py`)
  - Create forecast features: lags (1,3,6,12), seasonal dummies, holiday/Black‑Friday flags (optional).
  - Output narrow, model‑ready DataFrame keyed by `(country, series_kind, sa_flag, period)`.

- [ ] **Coordinator / CLI** (`/scripts/build_processed.py`)
  - Orchestrates clean → harmonize → features.
  - Writes `processing_log.parquet`.

### Configuration
- `processing.sa_preference: S|N`
- `processing.rebase_period: "2019-01"`
- `processing.lags: [1,3,6,12]`
- `processing.rolling_windows: [3,6,12]`
- `processing.keep_nsa_fallback: true`
- `paths.harmonized`, `paths.features`

### Data Quality Rules
- Reject rows with missing `period`, `country`, or `value_native`.
- Enforce monotonic month sequence per `(country, series_kind, sa_flag)`; log gaps.
- If `yoy_pct` computed, ensure prior‑12 month exists; else set null and log.
- Bound checks:
  - `mom_pct ∈ [-1.0, +1.0]` (−100% to +100%) unless flagged `out_of_bounds`.
  - `yoy_pct ∈ [-1.0, +2.0]` unless flagged.

### Observability
- Structured logs at INFO (row counts, durations) and WARNING (gaps, fallbacks).
- Emit **data quality summary** per run: null counts, duplicates, outliers detected.

## Validation Criteria
- [ ] Output conforms to `/docs/schema.md#21-harmonized-monthly-table-fact_retail_harmonized`.
- [ ] No duplicate keys in harmonized table.
- [ ] `period` column is normalized and continuous per series (gaps recorded).
- [ ] Derived metrics present where definable; undefined values explicitly null.
- [ ] Rebased series equals 100.0 at `rebase_period ± 0.5%`.
- [ ] Processing log contains `status='success'` with non‑zero row counts.

## Edge Cases
- Partial current month → mark `data_quality='partial_month'`, exclude from forecasts by default.
- Category not mappable → leave `category_code/name` null; do not drop.
- Series present in one country only → retain; comparisons guard for missing counterpart.

## Testing Requirements
- **Unit tests:** each function for date normalization, rebase, MoM/YoY, rolling windows.
- **Integration tests:** full pipeline on sample fixtures, producing harmonized + features.
- **Schema tests:** Pandera checks for inputs and outputs.
- **Determinism:** identical outputs given same inputs and config.

## Security & Integrity
- Never modify `/data/raw/**`.
- Overwrite processed Parquet atomically (write‑temp, move).
- Include `build_ts` on all outputs.

## Handoff Checklist
- [ ] `configs/config.yaml` finalized with processing defaults.
- [ ] Sample run artifacts present in `/data/processed/**`.
- [ ] Tests pass locally/CI; coverage ≥ 85% for processing modules.
- [ ] README updated with `python scripts/build_processed.py`.
- [ ] Implementation ready for assignment.