

# Feature: LLM Integration (Insights & NLQ)

## Problem Statement
Stakeholders want narrative explanations ("what happened and why") and natural‑language Q&A over the harmonized retail data. Current charts and KPIs lack contextual summaries, caveats, and business‑friendly language. We need a reproducible, guard‑railed LLM layer that derives insights from computed metrics (not raw tables), integrates with the dashboard/Gradio chat, and logs activity for auditability.

## Scope
Provide an LLM integration layer that:
- Generates **monthly executive summaries** grounded in KPIs (YoY, MoM, anomalies, forecast deltas).
- Supports **NLQ** (natural‑language questions) to retrieve and explain relevant metrics.
- Enforces **guardrails** (input validation, caveats for missing data, token limits) and logging.
- Exposes APIs/service functions for Streamlit (Insights panel) and optional Gradio chat.

## Inputs
- Harmonized data: `/data/processed/harmonized/fact_retail_harmonized.parquet`
- Forecasts: `/data/processed/forecasts/fact_retail_forecast.parquet`
- Anomalies (optional): `/data/processed/anomalies/*.parquet`
- Config: `/configs/config.yaml` (model provider, params, formatting)
- Prompt templates: `/llm/prompts/*.md`

## Outputs
- Narrative text blocks (Markdown/HTML) for dashboard and reports.
- NLQ answers with **numeric evidence** + references to filters/time windows used.
- Logs: `/data/processed/llm_logs/*.parquet` with `request_id, mode, prompt, response, provider, model, params_json, context_ref, created_ts`.

## Implementation Requirements

### Core Components
- [ ] **Prompt Builder** (`/llm/prompt_builder.py`)
  - Renders templates with explicit placeholders for: period, filters, KPIs (YoY, MoM, top deltas), anomaly flags, forecast summary.
  - Validates inputs; inserts caveats when data is incomplete (e.g., partial month).
- [ ] **Model Client** (`/llm/client.py`)
  - Provider‑agnostic wrapper (OpenAI/Anthropic); reads keys from env.
  - Configurable params (temperature, max tokens, model name) via config.
  - Retries on transient errors; timeouts respected.
- [ ] **Insight Service** (`/llm/insights.py`)
  - High‑level functions: `generate_monthly_summary(filters)`, `answer_question(query, filters)`.
  - Loads precomputed KPIs from harmonized/forecast tables; never queries raw directly.
  - Returns structured payload: `{text, kpis_used, caveats, charts?}`.
- [ ] **Router for NLQ** (`/llm/router.py`)
  - Classifies user intent (trend, compare, anomaly, forecast) → selects prompt template and data slice.
  - Normalizes/validates filters (country, series_kind, sa_flag, date range).
- [ ] **Logger** (`/llm/logger.py`)
  - Appends redacted prompt/response pairs to `llm_logs` Parquet with metadata.
- [ ] **Gradio/Streamlit Integration** (`/app/gradio_app.py`, `/app/streamlit_app.py`)
  - UI calls `insights.py` functions; presentation layer stays separate from prompt/model logic.

### Prompt Templates
- Store in `/llm/prompts/` with clear names and front‑matter:
  - `monthly_summary.md`, `compare_uk_us.md`, `anomaly_explain.md`, `forecast_explain.md`, `nlq_generic.md`.
- Template rules:
  - Always include: timeframe, selection filters, **numeric KPIs** (with units), anomaly flags, and forecast bands if requested.
  - Instruct the model to **cite numbers** from provided KPIs and to **state caveats** when data is missing/NSA fallback is used.
  - Avoid free‑form speculation; explain that causes are **hypotheses** unless supported by data provided.

### Guardrails & Validation
- Input validation: reject queries without required filters or with invalid values.
- Data availability checks: if KPIs missing, return a helpful error or a caveated response.
- Token limits: truncate context deterministically; prefer tabular KPI snippets over raw tables.
- Safety: redact secrets; block prompts that request PII or unrelated content.
- Deterministic mode for tests: `temperature=0`, fixed seeds (if provider supports), and golden outputs.

### Integration Patterns
- **Streamlit Insights Panel**: call `generate_monthly_summary` using current UI filters; render Markdown text + small KPI table and links to charts.
- **Gradio Chat (optional)**: single‑turn Q&A to `answer_question`; maintain short context (latest KPIs + forecast slice) for determinism.
- **Exports**: provide `Save summary` → Markdown/HTML export to `/data/processed/exports/`.

### Configuration
`configs/config.yaml`:
- `llm.provider: openai|anthropic`
- `llm.model: gpt-4o|claude-3-5-sonnet|...`
- `llm.params: { temperature: 0.2, max_tokens: 600 }`
- `llm.prompts_dir: ./llm/prompts`
- `llm.enable_logs: true`
- `llm.max_context_kpis: 50`

## Validation Criteria
- [ ] Summaries include **explicit metrics** (YoY, MoM, forecast ranges) that match computed values.
- [ ] Responses include caveats when inputs are partial/NSA fallback used.
- [ ] NLQ handler selects the correct template based on intent and filters.
- [ ] Logs written to `llm_logs` with non‑empty `request_id` and `created_ts`.
- [ ] No direct reads from `/data/raw/**` by LLM layer.

## Edge Cases
- Partial current month → insert caveat and avoid definitive claims.
- Sparse series (< 24 months) → disable forecast explanations; provide trend only.
- Conflicting filters (e.g., `country=UK` + `series_kind=sales_value` when not available) → return helpful error.
- Excessive query breadth → ask user to narrow filters.

## Testing Requirements
- Unit tests for prompt builder (rendered text matches golden templates given inputs).
- Mocked client tests for retry/timeout paths and parameter passing.
- Router tests covering intent classification & filter normalization.
- Integration test: end‑to‑end summary generation on fixtures; verify numbers embedded in text.
- Logging test: ensure redaction and required columns in `llm_logs`.

## Security & Privacy
- API keys only via environment; never logged or committed.
- Redact secrets from logs; store prompts/responses with redactions.
- Disallow PII or free‑text uploads into prompts.

## Handoff Checklist
- [ ] Config defaults set; provider/model resolvable from env.
- [ ] Prompt templates created in `/llm/prompts/` and referenced in code.
- [ ] Sample summaries generated and saved for docs.
- [ ] CI passing with coverage ≥ 85% on `/llm/**` modules.
- [ ] Implementation ready for assignment.