

# Feature: Testing & CI/CD

## Problem Statement
The project spans ingestion, processing, forecasting, anomalies, dashboard UI, and LLM insights. Without a clear testing spec and CI gates, regressions and schema drift will break the pipeline and degrade trust in outputs.

## Scope
Establish a unified testing strategy and CI/CD gates that cover unit, integration, end‑to‑end (E2E) smoke, contract/schema validation, performance sanity, and golden tests for prompts. Ensure repeatability, determinism, and actionable failure signals.

## Inputs
- Source code under `/ingestion`, `/processing`, `/forecasting`, `/analysis`, `/llm`, `/dashboard`.
- Schemas in `/docs/schema.md`.
- Test fixtures under `/tests/fixtures/**`.
- Config in `/configs/config.yaml`.

## Outputs
- Passing test suite with coverage report ≥ **85%**.
- CI artifacts: coverage XML/HTML, logs, golden diffs, E2E app logs.
- Clear exit codes failing the pipeline on violations (lint/type/coverage/test).

## Test Levels & Targets
- **Unit**: pure functions, prompt builders, model wrappers, utilities.
- **Integration**: module boundaries and pipelines (e.g., ingestion → processed; processed → forecasts).
- **E2E Smoke**: minimal run that loads fixtures, builds harmonized tables, generates a small forecast, and launches Streamlit headless without error.
- **Contract/Schema**: validate inputs/outputs against `/docs/schema.md` using `pandera` (preferred) or `pydantic`.
- **Golden Tests**: LLM prompt templates rendered from known KPIs in `/tests/golden/**`.
- **Performance Sanity**: critical paths under target (e.g., harmonization < 2s on fixtures).

## Tooling & Conventions
- **Framework**: `pytest`
- **Lint/Format**: `ruff`, `black --check`
- **Types**: `mypy` (strict optional)
- **Naming**: `tests/unit`, `tests/integration`, `tests/e2e`, `tests/golden`, `tests/fixtures`
- **Determinism**: fixed seeds; freeze time where relevant; avoid network/GUI in tests.

## CI/CD Pipeline (GitHub Actions or equivalent)
Steps (fail‑fast on error):
1. **Setup**: checkout, Python 3.11, cache deps.
2. **Lint/Type**: `ruff check .`, `black --check .`, `mypy .`.
3. **Unit + Integration**: `pytest -q --maxfail=1`.
4. **Coverage**: `pytest --cov=./ --cov-report=xml --cov-report=term-missing` (require ≥ 85%).
5. **E2E Smoke**: run a headless Streamlit route load with fixtures.
6. **Artifacts**: upload coverage, logs, and golden diffs.

## Fixtures & Data
- Place anonymized, minimal ONS CSV and Census JSON in `/tests/fixtures`.
- Build small harmonized and forecast Parquet fixtures for fast tests.
- Use `tmp_path` for file writes; never touch `/data/raw/**`.

## Mocking & Isolation
- Mock network calls with `responses`/`requests-mock`; simulate 5xx/429 and retries.
- Stub file downloads; checksum logic must still validate.
- Mock LLM providers; return canned responses.

## Contracts & Validation
- Encode schemas via `pandera` models matching `/docs/schema.md`.
- Validate at boundaries: post‑ingestion, post‑processing/harmonization, forecasts, anomalies, LLM logs.
- Fail on unknown columns, wrong dtypes, or invalid domain values (e.g., `sa_flag` not in `{S,N}`).

## Forecasting Specifics
- Rolling‑origin backtests; verify metrics (MAPE, RMSE, MAE) on synthetic series.
- Confidence intervals must satisfy `lower_ci ≤ forecast ≤ upper_ci`.
- Selection logic picks best model by primary metric with tie‑breakers.

## Dashboard & Gradio
- Import modules without side effects.
- Headless smoke: ensure main Streamlit route renders with fixtures; basic widget interactions simulated where feasible.

## LLM Layer
- Prompt builder golden tests compare rendered text to expected files.
- Post‑processing ensures numeric evidence is present and caveats included when required.
- Logs written to `/data/processed/llm_logs` with required columns.

## Acceptance Criteria
- [ ] All tests pass locally and in CI with coverage ≥ **85%**.
- [ ] Lint (`ruff`), format (`black --check`), and types (`mypy`) pass.
- [ ] Contract checks succeed for all pipeline boundaries.
- [ ] E2E smoke launches Streamlit without exceptions using fixtures.
- [ ] CI uploads coverage and logs as artifacts.

## Edge Cases
- Partial month handling reflected in KPIs and narratives (test presence of caveat).
- Missing months: processing logs warning; KPIs computed where defined.
- Zero/near‑zero series: prefer MAE over MAPE; tests assert behavior.

## Security & Privacy
- No secrets in tests or fixtures; `.env` not loaded by default.
- Redact any accidental sensitive tokens in logs; validate logs contain no secrets.

## Handoff Checklist
- [ ] Test tree scaffolded with sample fixtures and example tests.
- [ ] CI configured and green on initial run.
- [ ] README updated with local test instructions (`pytest`, coverage, lint/type checks).
- [ ] Implementation ready for assignment.