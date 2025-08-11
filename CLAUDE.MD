

# CLAUDE.md — AI Business Intelligence Assistant (UK vs US Retail)

**Purpose**  
This file is the project’s top-level memory for Claude Code. It provides the context, rules, and imports Claude needs to work productively across data ingestion, harmonization, analysis/forecasting, dashboards (Streamlit), and LLM insights (Gradio/Streamlit chat).

---

## 1) Project Overview
- **Goal:** Compare and forecast UK vs US retail trends using official government data, surface anomalies, and generate natural‑language insights.
- **End Deliverables:**  
  1) Streamlit dashboard (trends, YoY/MoM, forecast bands, anomaly flags).  
  2) Optional Gradio chat for “Ask the data” insights.  
  3) Reproducible data pipeline (ONS CSV + Census API).  
- **Primary Users:** Analysts, marketers, operations leaders who want macro retail signals.

---

## 2) Tech Stack (pin major versions)
- **Runtime:** Python 3.11+  
- **Core:** pandas, numpy, pyarrow, duckdb, requests
- **Viz:** plotly (primary) + matplotlib
- **Forecasting:** prophet *or* statsmodels (ARIMA/ETS); scikit-learn for utilities
- **Orchestration/LLM:** LangChain; OpenAI/Anthropic client (env-configured)
- **Apps:** Streamlit (dashboard), Gradio (optional chat demo)
- **Quality:** pytest, coverage, ruff, black, mypy (strict optional)

---

## 3) Project Structure (authoritative)
```
/app
  streamlit_app.py          # dashboard entry
  gradio_app.py             # optional chat UI
/ingestion                  # ONS CSV + Census API clients
/processing                 # cleaning, joins, feature engineering
/forecasting                # models, backtests, metrics
/analysis                   # EDA, anomaly detection
/llm                        # prompts, chains, guards
/configs                    # config.yaml, logging.ini
/data
  /raw                      # downloaded CSV/json (read-only)
  /processed                # parquet/duckdb tables
/docs                       # project-level documentation, schemas, diagrams
/specs                      # functional specifications for each pipeline stage
/instructions               # Claude instruction files (scoped)
/tests                      # unit/integration tests
/scripts                    # one-off utilities (refresh, seed)
README.md
CLAUDE.md
```

**Rules**
- Keep **pure functions** in modules; no I/O in core transforms.
- Separate **UI** (Streamlit/Gradio) from **data logic** (modules).
- All data writes go to `/data/processed` (parquet/duckdb), never overwrite `/data/raw`.

---

## 4) Commands (don’t guess; use these)
- **Install:** `pip install -r requirements.txt` (or `uv pip install -r requirements.txt`)
- **Run dashboard:** `streamlit run app/streamlit_app.py`
- **Run chat (optional):** `python app/gradio_app.py`
- **Tests:** `pytest -q`
- **Lint/format:** `ruff check . && black .`
- **Refresh data:** `python scripts/refresh_all.py`

---

## 5) Environment & Secrets
- Use `.env` (not committed) or your environment for secrets.
- **Required variables:**
  - `CENSUS_API_KEY` (US API)
  - `OPENAI_API_KEY` (if used) / `ANTHROPIC_API_KEY` (if used)
  - `DATA_DIR` (defaults to `./data` if unset)
- Never print or log API keys. Prompts must not embed secrets or PII.

---

## 6) Coding Style & Conventions
- Python: type‑hint everything; docstrings follow **NumPy** style.
- Naming: `snake_case` for functions/vars/files; `PascalCase` for classes.
- Pandas: avoid chained indexing; use `.loc`; prefer `assign` and pure transforms.
- Logging over prints; respect `logging.ini`.
- Errors: raise explicit exceptions; add context (`from e`).

---

## 7) Repository Etiquette
- Branches: `main` (stable), `dev` (integration), `feat/<slug>`, `fix/<slug>`.
- Commits: **Conventional Commits** (e.g., `feat(ingestion): add ONS CSV loader`).
- PRs must include: scope description, screenshots (UI), and before/after metrics (if models).

---

## 8) Core Files & Utilities
- `/configs/config.yaml` — single source of truth for paths, feature flags, model params.
- `/ingestion/ons_csv.py` — UK ONS Retail Sales Index loader.
- `/ingestion/us_census_api.py` — US MRTS API client.
- `/processing/harmonize.py` — align frequency, SA flags, compute YoY/MoM, rebase.
- `/forecasting/models.py` — Prophet/ARIMA wrappers + backtests.
- `/analysis/anomalies.py` — residual‑based z‑scores, rule flags.
- `/llm/insights.py` — chains that turn KPIs into narratives (guarded).

---

## 9) “Do Not Touch” List
- `/data/raw/**` — immutable; add new files, never edit existing ones.
- API schemas & column contracts in `/docs/schema.md` — changing them requires a migration note in PR.
- `config.yaml` keys — add new keys; don’t repurpose existing without deprecation note.
- Forecast evaluation protocol (backtest split, metrics) — keep consistent for comparability.

---

## 10) AI Prompting Principles
- Always **derive** insights from computed KPIs, not raw tables. Provide numeric evidence.
- Template prompts live in `/llm/prompts/*.md`; keep parameters (dates, KPIs) explicit.
- Add guardrails: empty datasets, partial months, or missing SA flag → respond with a caveat.
- Log prompts & responses to `/data/processed/llm_logs/` (redact secrets).

---

## 11) Chat Modes (single active at a time)
- **Planning Mode** — milestone planning, scope, acceptance criteria.
- **DataOps Mode** — ingestion, schemas, cleaning, tests for loaders.
- **Analytics Mode** — EDA, harmonization, metrics, anomaly rules.
- **Forecasting Mode** — model selection, backtests, error analysis.
- **Dashboard Mode** — Streamlit views, UX, state mgmt.
- **Insights Mode** — LLM narratives, evaluation, guardrails.
Switch modes by stating: `Switch to <Mode>`.

---

## 12) Imports (docs & instructions)

## Documentation
- @docs/architecture.md
- @docs/data-sources.md
- @docs/schema.md
- @docs/forecasting-methods.md
- @docs/insights.md

## Instruction Sets
- @instructions/data-ingestion.instructions.md
- @instructions/data-processing.instructions.md
- @instructions/forecasting.instructions.md
- @instructions/dashboard.instructions.md
- @instructions/llm-integration.instructions.md
- @instructions/testing.instructions.md

## Specs
- @specs/insights.spec.md
- @specs/data-ingestion.spec.md
- @specs/data-processing.spec.md
- @specs/forecasting.spec.md
- @specs/dashboard.spec.md
- @specs/llm-integration.spec.md
- @specs/testing.spec.md

---

 
## 13) Acceptance Criteria (MVP)
- Data refresh pulls latest ONS CSV + Census API; harmonized monthly table produced.
- Dashboard renders UK vs US YoY lines + forecast band with CI.
- Anomalies flagged and explorable.
- Insights panel answers: “What happened last month/quarter?” with numeric evidence + caveats.
- Tests cover loaders, harmonizer, and at least one model backtest.

**End of CLAUDE.md**
