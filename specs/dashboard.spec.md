

# Feature: Dashboard (Streamlit + optional Gradio Chat)

## Problem Statement
Stakeholders need a clear, interactive way to explore UK vs US retail KPIs, forecasts, anomalies, and AI‑generated insights. Current notebook‑based exploration is not suitable for non‑technical users and lacks repeatable UX, performance controls, and deployment standards.

## Scope
Deliver a production‑ready dashboard that:
- Renders harmonized KPIs and comparative UK/US trends.
- Shows forecast trajectories with confidence bands and backtest metrics.
- Surfaces anomaly flags with explanations.
- Integrates an Insights panel that summarizes the latest period and variances.
- Optionally exposes an **LLM chat interface (Gradio)** for “ask the data” Q&A.

## Inputs
- `/data/processed/harmonized/fact_retail_harmonized.parquet`
- `/data/processed/forecasts/fact_retail_forecast.parquet`
- `/data/processed/anomalies/*.parquet` (optional if generated)
- `/data/processed/llm_logs/*.parquet` (for audit view)
- `/configs/config.yaml` (UI flags, defaults, data paths)

## Outputs
- Streamlit application in `/dashboard/app.py` (or `/app/streamlit_app.py` per repo convention)
- Optional Gradio chat app in `/dashboard/chat.py` (or `/app/gradio_app.py`)
- Export features:
  - CSV/Parquet downloads for filtered tables
  - PNG/SVG chart exports (if feasible) to `/data/processed/exports/`
- Logs to `/logs/dashboard/` for user interactions and performance metrics

## Implementation Requirements

### Core Pages/Sections
- [ ] **Overview**
  - KPI tiles (latest YoY, MoM, rolling averages) for UK and US
  - Last 12–36 months trend lines with toggle for SA/NSA
  - “This Month in Retail” narrative (from Insights module)
- [ ] **Forecasts**
  - Model selector (prophet/arima/ets/auto)
  - Horizon selector (6/12 months)
  - Forecast chart with CI; backtest metrics table (MAPE, RMSE, MAE)
  - Download forecast slice as CSV
- [ ] **Anomalies**
  - Table of flagged months with rule IDs, z‑scores, and context metrics
  - Quick filters (country, series_kind, date range)
  - Link to the month on the trend chart
- [ ] **Comparison**
  - UK vs US YoY comparison plot with correlation and diff stats
  - Rebase toggle (rebased=100 at chosen period)
  - Category drilldown where mapping available
- [ ] **Insights**
  - Latest period summary (numeric evidence, caveats)
  - “Ask a question” text box using LLM layer (optional)
  - History of generated insights (from `llm_logs`)
- [ ] **Admin (hidden / debug)**
  - Data freshness status (last build_ts per table)
  - File sizes, row counts, and schema checks
  - Toggle feature flags from config (dev only)

### UI/UX Standards
- Use consistent typography and spacing; avoid clutter.
- All interactive controls on the left sidebar; charts and tables on the main area.
- Provide sensible defaults that render instantly on load with sample data.
- Use **Plotly** for interactive charts (zoom, hover tooltips, export).
- Accessibility: alt text for images, high‑contrast colorways when possible.

### Performance
- Cache costly operations with `st.cache_data` / `st.cache_resource`.
- Read Parquet with `pyarrow` and filter early (pushdown predicates).
- Target initial render < 2s on sample dataset; < 5s on full.
- Avoid recomputing KPIs when only style controls change.

### Architecture
- Keep **UI** and **logic** separate:
  - `/dashboard/components/*` for charts, kpis, tables
  - `/dashboard/state.py` for global filters and cached loaders
  - `/dashboard/services.py` for data access functions
- Respect canonical schemas defined in `/docs/schema.md`.

### Configuration
- `dashboard.defaults` (country, series, SA flag, date window)
- `dashboard.features` (enable_anomalies, enable_chat, enable_downloads)
- `dashboard.styles` (theme, number formats)

### Telemetry & Logging
- Log page views and filter changes to `/logs/dashboard/usage.log` (rotating)
- Log errors with stack traces to `/logs/dashboard/errors.log`
- Optional: basic perf timings (data load, render) to `/logs/dashboard/perf.log`

## Validation Criteria
- [ ] Overview page renders KPIs and trends without errors using processed data.
- [ ] Forecast page displays CI bands and backtest metrics for selected series.
- [ ] Anomalies page lists flags and supports filtering and deep link to trend view.
- [ ] Comparison page overlays UK vs US series; rebase toggle works.
- [ ] Insights page shows narrative aligned with current filters; chat works if enabled.
- [ ] Downloads produce non‑empty files with the same filter selection.
- [ ] Admin page displays freshness and schema checks.

## Edge Cases
- No data for selected filter → show friendly placeholder with guidance.
- Partial month present → display warning badge in KPI tiles.
- Missing category mapping → disable category drilldown gracefully.
- Large files → fall back to paginated tables and downsampled plots.

## Testing Requirements
- **Unit**: component functions (KPIs, chart builders), data access services.
- **Integration**: simulate page loads with fixture data; verify rendering and callbacks.
- **E2E smoke**: run Streamlit in headless mode; assert main routes load.
- **Contract**: verify schemas for inputs consumed by the dashboard.

## Security & Privacy
- No secrets in UI; read keys only in backend modules.
- Only aggregated, non‑PII data shown.
- Redact sensitive tokens from logs.

## Deployment
- Local run: `streamlit run dashboard/app.py`
- Container image with minimal base (e.g., `python:3.11-slim`) and healthcheck.
- Cloud deploy targets: Streamlit Community Cloud, Render, or internal infra.
- Document dependencies in `/requirements-dashboard.txt`.

## Handoff Checklist
- [ ] Defaults in `config.yaml` validated; app loads with no manual steps.
- [ ] Sample screenshots added to `README.md`.
- [ ] CI job runs a headless smoke test.
- [ ] Implementation ready for assignment.