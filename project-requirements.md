# AI Business Intelligence Assistant (UK vs US Retail)

## 1. Project Title & Summary
**AI Business Intelligence Assistant (UK vs US Retail)**

This project aims to build an intelligent analytics tool for comparing and forecasting retail sales trends in the UK and US. Leveraging government data, the system will provide interactive dashboards, advanced analytics, and LLM-powered insights to support business decision-making and economic monitoring.

## 2. Objectives
- Ingest and harmonize retail sales data from official UK and US sources.
- Enable direct comparison of retail trends between the two countries.
- Provide automated time series forecasting and anomaly detection.
- Deliver interactive dashboards for data exploration and reporting.
- Integrate an LLM-powered assistant for natural language insights and queries.

## 3. Data Sources
- **UK Retail Sales Index (ONS)**
  - Source: [ONS Retail Sales Index](https://www.ons.gov.uk/businessindustryandtrade/retailindustry/datasets/retailsales)
  - Format: CSV
  - Key variables: Date (monthly), Value (GBP), Volume, Seasonally Adjusted/Unadjusted, Category breakdowns.
  - Notes: Downloadable as CSV; pay attention to series codes and metadata.

- **US Monthly Retail Trade (Census Bureau)**
  - Source: [US Census Bureau Monthly Retail Trade API](https://www.census.gov/data/developers/data-sets/economic-indicators/retail-trade.html)
  - Format: JSON via API
  - Key variables: Date (monthly), Value (USD), Seasonally Adjusted/Unadjusted, Category breakdowns.
  - Notes: Requires API key; refer to documentation for endpoints and variable definitions.

## 4. Data Access Plan
- **UK Data**
  - Download CSV from ONS portal (manual or scripted).
  - Parse and preprocess: select relevant series, parse dates, handle missing data.
- **US Data**
  - Access via Census Bureau API (using requests or similar).
  - Extract relevant time series, parse dates, convert to DataFrame.
- **General Preprocessing**
  - Normalize column names.
  - Handle missing or anomalous entries.
  - Store raw and cleaned versions for reproducibility.

## 5. Harmonization Strategy
- **Units**
  - Convert all values to a common currency (e.g., USD or GBP) using historical exchange rates, or present both.
- **Timeframes**
  - Align on monthly frequency; ensure matching date ranges.
- **Adjustments**
  - Use seasonally adjusted series for both countries for comparability.
  - Document any differences in retail sector definitions.
- **Categories**
  - Map similar retail categories where possible for category-level analysis.

## 6. Core Features
- Data ingestion pipelines for both sources.
- Harmonization and preprocessing modules.
- Exploratory Data Analysis (EDA) tools and summary statistics.
- Automated time series forecasting (e.g., Prophet, ARIMA).
- Anomaly detection for outlier events.
- Interactive dashboard (Streamlit) for visualization and exploration.
- LLM-powered assistant for natural language Q&A, summaries, and insights.

## 7. Architecture Overview
```
+----------------+      +-----------------+      +-------------------+      +---------------------+      +-------------------+      +---------------------+
| Data Ingestion | ---> | Preprocessing & | ---> | Harmonization &   | ---> | Analysis & Modeling | ---> | Dashboard (Streamlit) |--->| LLM Assistant (opt. Gradio) |
| (UK CSV / US   |      | Cleaning        |      | Alignment         |      | (EDA, Forecasts,    |      |                     |     |                     |
|  API)          |      |                 |      |                   |      |  Anomalies)         |      |                     |     |                     |
+----------------+      +-----------------+      +-------------------+      +---------------------+      +-------------------+      +---------------------+
```
- **Dashboard:** Built with Streamlit for interactive exploration.
- **LLM Assistant:** (Optional) Gradio or Streamlit chat interface for NLQ and insights.

## 8. Milestones & Timeline
1. **Data Ingestion & Preprocessing** (Week 1)
   - Scripts for downloading and cleaning UK/US data.
2. **Data Harmonization** (Week 2)
   - Unit, frequency, and category alignment.
3. **Exploratory Analysis & Modeling** (Week 3)
   - EDA, forecasting, anomaly detection modules.
4. **Dashboard Development** (Week 4)
   - Streamlit app with visualizations and interactive features.
5. **LLM Integration** (Week 5)
   - Add natural language Q&A and insights layer.

## 9. Evaluation Metrics
- **Forecast Accuracy:** RMSE, MAE, or MAPE on holdout data.
- **User Experience:** Dashboard usability, response time, clarity.
- **Insight Quality:** Relevance and correctness of LLM-generated summaries.
- **Data Freshness:** Ability to update with latest available data.

## 10. Stretch Goals
- Category-level retail comparisons and drilldowns.
- Automated PDF/HTML reporting exports.
- Advanced NLQ (natural language query) features for custom analytics.
- Integration with external economic indicators (e.g., inflation, employment).
- Alerting for significant anomalies or trend changes.