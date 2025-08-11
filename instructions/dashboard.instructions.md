

# Dashboard Instructions

## Scope
These instructions cover the implementation of all dashboard-related features for this project. The dashboard will be built using **Streamlit** as the primary UI framework and may optionally integrate **Gradio** for interactive chat/LLM-driven insights.

## Goals
- Provide a clear, interactive interface for visualizing KPIs, forecasts, anomalies, and insights.
- Ensure separation of **data processing**, **forecasting**, and **visualization** layers.
- Allow non-technical users to explore data trends and generated insights easily.

## General Rules
1. **Code Organization**
   - All dashboard code lives in `/dashboard`.
   - Separate `app.py` (entry point) from component modules in `/dashboard/components`.
   - Avoid hardcoding constants; use `/configs/config.yaml` for all configurable values.
2. **Data Access**
   - All data must be loaded from `/data/processed` or via the pipeline functions; never access `/data/raw` directly.
   - Implement caching (`st.cache_data` / `st.cache_resource`) for expensive computations.
3. **Design**
   - Keep UI clean and focused; avoid visual clutter.
   - Ensure mobile responsiveness.
   - Group related KPIs and charts in tabs or accordions.
4. **Performance**
   - Minimize re-renders by isolating stateful widgets.
   - Use lightweight charting libraries (`plotly`, `altair`) with efficient data subsets.

## Functional Requirements
### Data Overview Page
- Display summary KPIs (YoY growth, MoM change, rolling averages).
- Show recent anomalies flagged by the anomaly detection pipeline.
- Provide a dropdown to select dataset (UK Retail Sales, US Census Retail, or combined).

### Forecasting Page
- Allow selection of forecast model and parameters.
- Display forecast plots with confidence intervals.
- Show model performance metrics (MAPE, RMSE).
- Enable download of forecast data as CSV.

### Insights & LLM Page
- Integrate with LLM module for narrative summaries.
- Display contextual prompts and responses.
- Allow filtering insights by dataset, metric, and time range.

### Comparison Page
- Side-by-side view of UK vs US metrics.
- Percentage differences, correlation coefficients.
- Interactive chart toggles for series selection.

## Interactivity Rules
- Use widgets for user inputs; avoid requiring code edits.
- Default views should load within 2 seconds on sample data.
- Update charts and metrics reactively when filters change.

## Testing Requirements
- **Unit Tests**: Test all component functions in isolation.
- **Integration Tests**: Load the app with sample processed data to verify components render without errors.
- **E2E Smoke Tests**: Launch the full app in headless mode to ensure routing and interaction work.

## Security & Integrity
- No sensitive information in UI.
- Only expose aggregated or anonymized data.
- Log user interactions (filter changes, downloads) for analytics in `/logs/dashboard/`.

## Deployment
- App must run locally (`streamlit run app.py`) and in containerized environments.
- Include `/requirements-dashboard.txt` for dependencies specific to UI.
- Document environment variables needed for API or LLM integration in `/docs/dashboard.md`.