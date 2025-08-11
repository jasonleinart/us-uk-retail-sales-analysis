

# Feature: Data Ingestion

## Problem Statement
We need a reliable, repeatable, and observable pipeline to ingest **UK ONS Retail Sales Index (CSV)** and **US Census Monthly Retail Trade (API)** data. Current ad‑hoc downloads lack schema validation, provenance, retry logic, and versioned storage, which creates breakage in downstream processing, forecasting, and insights.

## Scope
Implement the ingestion layer that:
- Downloads the latest ONS CSV(s) and captures MRTS time‑series via Census API.
- Normalizes to a common monthly period key, captures metadata (SA flags, categories), and persists **immutable raw artifacts** with checksums.
- Emits tidy DataFrames for downstream processing while preserving original sources under `/data/raw`.

## Inputs
- **ONS Retail Sales Index CSV/XLS** (public file URL determined from the latest ONS release).
- **Census MRTS API** (`/data/timeseries/eits/mrts`) requiring `CENSUS_API_KEY` and query parameters.
- **configs/config.yaml**: source URLs, API params, save paths, rebase period, SA preference, retry settings.

## Outputs
- Immutable raw files:
  - `/data/raw/uk-retail-sales/<yyyy-mm-dd>/ons_retail_sales_<release_id>.csv`
  - `/data/raw/us-retail-trade/<yyyy-mm-dd>/mrts_<params_hash>.json`
- Tidy DataFrames saved as Parquet:
  - `/data/processed/raw_uk_ons.parquet`
  - `/data/processed/raw_us_mrts.parquet`
- Provenance logs:
  - `/data/processed/ingestion_log.parquet` (source, params, checksum, row counts, runtime)

## Implementation Requirements

### Core Components
- [ ] **ONS Loader** (`/ingestion/ons_csv.py`)
  - Discover / resolve latest ONS download URL (allow override via config).
  - Download with streaming + checksum (SHA256).
  - Extract required columns & SA flags; map to canonical fields.
  - Validate schema & required headers; normalize dates to `YYYY-MM-01`.
  - Save original file under `/data/raw/uk-retail-sales/<date>/…` and create Parquet view `/data/processed/raw_uk_ons.parquet`.

- [ ] **Census MRTS Client** (`/ingestion/us_census_api.py`)
  - Read `CENSUS_API_KEY` from env; refuse to run if missing (clear error).
  - Build query for national total (defaults) with support for categories via config.
  - Robust retries (exponential backoff, jitter) and 5xx/429 handling.
  - Convert JSON to tidy DataFrame; normalize to `YYYY-MM-01`.
  - Save response snapshot to `/data/raw/us-retail-trade/<date>/…` and Parquet view `/data/processed/raw_us_mrts.parquet`.

- [ ] **Coordinator / CLI** (`/scripts/refresh_all.py`)
  - Orchestrates ONS then MRTS ingestion.
  - Writes ingestion log row with status, duration, counts, checksums.
  - Exit non‑zero on validation failures.

### Configuration
- `configs/config.yaml` keys:
  - `sources.ons.url`, `sources.ons.sa_preference`
  - `sources.census.api_base`, `sources.census.params` (category codes, SA flag, time range)
  - `io.data_dir`, `io.raw_dir`, `io.processed_dir`
  - `network.max_retries`, `network.backoff_min/max`, `network.timeout_s`

### File & Path Conventions
- All raw writes go under date‑stamped subfolders; **never overwrite** existing files.
- Parquet outputs are versioned by a `build_ts` column and overwritten **atomically** (write‑temp then move).

### Observability
- Structured logging with `logging.ini`.
- Per‑run `ingestion_log.parquet` fields: `run_id`, `source`, `params_json`, `row_count`, `checksum`, `duration_ms`, `status`, `error_message`.

## API / CLI Contracts
- `python scripts/refresh_all.py --sources [ons|census|both] --since 2015-01 --sa S --categories 44X72`
  - **Exit codes**: `0` success; `2` validation error; `3` network error; `4` config error.
- Module functions:
  - `ons_csv.load_latest(config) -> pd.DataFrame`
  - `us_census_api.fetch(config) -> pd.DataFrame`

## Validation Criteria
- [ ] ONS header & schema validation passes; required columns present.
- [ ] MRTS API returns expected fields; rate‑limit/retry path covered.
- [ ] All rows have normalized `period=YYYY-MM-01`; no invalid dates.
- [ ] Checksums recorded and non‑empty; raw paths exist on disk.
- [ ] No duplicates on `(series_id, period)` within each source file.
- [ ] Parquet outputs readable by downstream processing; row counts > 0.
- [ ] Ingestion log row appended with `status='success'`.

## Edge Cases
- Missing months in either dataset → log warning, do not fabricate rows.
- Partial current month (incomplete) → mark `data_quality='partial_month'` in downstream schema.
- Network failures / 5xx → retry policy kicks in; after max retries, fail with `exit 3`.
- Schema drift (new/removed columns) → hard fail with clear message and sample diff.

## Testing Requirements
- **Unit tests** for URL resolution, JSON→DF conversion, date normalization, checksum calculation.
- **Integration tests** using fixtures (sample ONS CSV, sample MRTS JSON) for full pipeline run.
- **Network mocks** to exercise retry/backoff logic and error codes.
- **Contract tests**: validate outputs against `/docs/schema.md` using `pandera`.

## Security
- `CENSUS_API_KEY` via environment only; never logged or written to disk.
- Redact query parameters containing secrets from logs.
- Do not upload `/data/raw/**` to remote unless explicitly configured.

## Handoff Checklist
- [ ] `configs/config.yaml` finalized with default params and paths.
- [ ] Logging set up; sample run produces artifacts in `/data/raw` and `/data/processed`.
- [ ] Tests pass locally and in CI; coverage ≥ 85% for ingestion modules.
- [ ] README updated with quick‑start and CLI usage.
- [ ] Implementation ready for assignment.