


# Project Architecture

## Overview
This document describes the high-level architecture for the **Business Intelligence Retail Forecasting** project. The architecture is designed for modularity, scalability, and clarity, enabling smooth integration of data ingestion, processing, forecasting, LLM-driven insights, and dashboard visualization.

---

## Component Diagram
**Core Modules**:
1. **Data Ingestion**
   - Sources:
     - UK Retail Sales Index (CSV)
     - US Census Bureau Retail Data (API)
   - Scripts in `/data_ingestion` handle downloading, parsing, and saving raw data to `/data/raw/`.
   - Output: Versioned raw datasets.

2. **Data Processing**
   - Cleans, harmonizes, and transforms raw datasets into a unified schema.
   - Handles missing values, seasonal adjustments, and KPI derivation.
   - Output saved in `/data/processed/`.

3. **Forecasting**
   - Applies statistical and ML-based forecasting models (ARIMA, Prophet, ETS).
   - Generates forecasts with confidence intervals.
   - Outputs stored in `/data/processed/forecasts/`.

4. **Anomaly Detection**
   - Uses residual analysis from forecasts to flag anomalies.
   - Saves anomaly flags alongside forecasts for dashboard display.

5. **LLM Integration**
   - Generates narrative insights from KPIs and forecasts.
   - Uses prompt templates stored in `/llm/prompts/`.
   - Outputs redacted and logged to `/data/processed/llm_logs/`.

6. **Dashboard**
   - Built in Streamlit for interactive exploration of KPIs, forecasts, anomalies, and insights.
   - Reads processed data and LLM outputs.
   - Includes multiple pages (Overview, Forecasting, Insights, Comparison).

---

## Data Flow
```mermaid
flowchart LR
    A[Data Sources] -->|CSV Download| B[Data Ingestion]
    A2[API Request] -->|JSON Fetch| B
    B --> C[Data Processing]
    C --> D[Forecasting]
    D --> E[Anomaly Detection]
    C --> F[LLM Integration]
    D --> F
    C --> G[Dashboard]
    D --> G
    F --> G
```

---

## Directory Structure
```
/data
    /raw                # Versioned source data
    /processed          # Cleaned, unified datasets
        /forecasts      # Forecast outputs
        /llm_logs       # Redacted LLM responses
/data_ingestion         # Scripts for downloading/ingesting data
/data_processing        # Scripts for cleaning/transforming data
/forecasting            # Forecast model training and evaluation
/anomaly_detection      # Residual-based anomaly detection
/llm                    # Prompt templates and integration code
/dashboard              # Streamlit app components
/instructions           # Instruction rule files for each module
/docs                   # Documentation files
/tests                  # Unit/integration/E2E tests
```

---

## Technology Stack
- **Languages**: Python
- **Data Processing**: Pandas, NumPy
- **Forecasting**: Prophet, statsmodels
- **Dashboard**: Streamlit, Plotly, Altair
- **LLM**: OpenAI API (configurable)
- **Testing**: pytest
- **Version Control**: Git/GitHub
- **Containerization**: Docker (optional for deployment)

---

## Extensibility
The architecture is modular:
- New data sources can be added by creating a loader in `/data_ingestion` and mapping it in `/configs/config.yaml`.
- Forecasting models are pluggable via a common interface.
- Dashboard pages can be added without affecting core processing logic.

---

## Security Considerations
- All API keys and credentials are stored in environment variables.
- Sensitive data is redacted before logging.
- No raw personally identifiable information (PII) is stored.
