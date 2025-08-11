

# Testing Instructions

## Scope
These instructions apply to all automated tests across this project. They cover unit, integration, end‑to‑end (E2E), data validation, forecasting evaluation, LLM output checks, and CI enforcement.

## Testing Pyramid & Targets
- **Unit tests** (majority): Pure functions in `/ingestion`, `/processing`, `/forecasting`, `/analysis`, `/llm` (prompt builders only).  
- **Integration tests**: Module boundaries and full data pipeline from raw → processed (with mocks for external calls).  
- **E2E smoke tests**: Minimal run that loads sample data, builds harmonized tables, produces a forecast, and renders Streamlit routes without error.  
- **Contract/data schema tests**: Validate input and output tables against `/docs/schema.md`.  
- **Performance sanity** (optional): Ensure critical paths run under budget (e.g., < 2s for harmonization on sample dataset).

## Conventions
- **Framework**: `pytest`  
- **Naming**: files `test_*.py`; tests `test_*` functions; classes `Test*`  
- **Location**: `/tests/unit`, `/tests/integration`, `/tests/e2e`, `/tests/fixtures`, `/tests/golden`  
- **Determinism**: Set seeds; avoid wall‑clock timing assertions; freeze time when needed.  
- **Type checks & lint**: Run `mypy`, `ruff`, and `black --check` in CI.

## Running Tests
- All tests: `pytest -q`
- Unit only: `pytest tests/unit -q`
- Integration only: `pytest tests/integration -q`
- E2E: `pytest tests/e2e -q`
- Coverage (target ≥ **85%**): `pytest --cov=./ --cov-report=term-missing`

## Fixtures & Test Data
- Place static sample data under `/tests/fixtures`. Do **not** commit real API results.  
- Use **factory** helpers to create DataFrames with minimal columns needed for each test.  
- Use temporary directories via `tmp_path`/`tmp_path_factory`; never write to `/data/raw`.  
- Provide a small **sample ONS CSV** and **sample Census JSON** fixtures reflecting real schemas but anonymized/minified.

## Mocking External Services
- **Do not** call live APIs in tests.  
- Mock network I/O with `responses` or `requests-mock`.  
- For file downloads, stub out HTTP and return fixture bytes; checksum logic must still pass.  
- Ensure retry/backoff paths are covered (simulate transient 5xx → success).

## Schema & Contract Validation
- Enforce schemas defined in `/docs/schema.md` using `pandera` (preferred) or `pydantic` models.  
- Validate at key boundaries:
  - Ingestion outputs (post‑loader)
  - Post‑processing harmonized tables
  - Forecast outputs (columns: `date`, `forecast`, `lower_ci`, `upper_ci`)
- Fail fast on unknown/extra columns or invalid dtypes.

## Processing Tests
- Cleaning: missing values, duplicates, incorrect formats.  
- Harmonization: monthly alignment, seasonal‑adjusted filters, rebase=100, YoY/MoM calculations.  
- Category mapping and currency/unit normalization (when enabled).

## Forecasting Tests
- Backtesting protocol: rolling‑origin split reproducibility.  
- Metric calculations (MAPE, RMSE, MAE) correctness on known small series.  
- Confidence interval presence and monotonicity of bounds (`lower_ci ≤ forecast ≤ upper_ci`).  
- Model selection logic picks best by metric (tie‑break documented).

## Anomaly Detection Tests
- Residual‑based z‑score flags on synthetic series with injected anomalies.  
- Threshold configurability via `configs/config.yaml`.  
- No false positives on flat/noise‑free series.

## LLM Tests (Deterministic Layer Only)
- **Prompt builders**: golden‑file tests comparing rendered prompts to expected templates in `/tests/golden/prompts/`.  
- **Insight post‑processing**: validate numeric extraction and caveat injection when inputs are incomplete.  
- **Do not** hit external LLMs: mock client and return canned responses.

## Streamlit/Gradio Tests
- Import app modules without side effects.  
- Use `streamlit.web.bootstrap.run` **only** in E2E smoke with `--headless` if needed.  
- Verify key routes initialize with mocked data stores.

## CI Requirements
- GitHub Actions (or equivalent) must run:
  - `ruff`, `black --check`, `mypy`
  - `pytest --cov`
- Block merge if:
  - Coverage < **85%**
  - Lint/type checks fail
  - Any test fails

## Reporting & Artifacts
- Store coverage XML/HTML in CI artifacts.  
- Save failed test diffs for golden‑file tests.  
- For E2E, store minimal app logs to help diagnose failures.

## Security & Compliance
- Never write to `/data/raw` in tests.  
- Redact secrets in logs; ensure `.env` is not loaded during tests unless explicitly mocked.  
- Ensure tests pass on clean environment (no network, no GUI).

## Acceptance Test Checklist (MVP)
- Fresh run produces harmonized monthly table.  
- Forecast file saved to `/data/processed/forecasts/*`.  
- Anomalies are flagged for injected events.  
- LLM insights function returns narrative with numeric evidence and caveats.  
- Streamlit app starts without exceptions using sample data.