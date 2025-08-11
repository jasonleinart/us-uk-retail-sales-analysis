# Dashboard Requirements Document
**AI Business Intelligence Assistant (UK vs US Retail)**

## Executive Summary
This document defines comprehensive requirements for an interactive dashboard that visualizes UK vs US retail trends, forecasts, anomalies, and AI-generated insights. The dashboard serves as the primary interface for stakeholders to explore retail data, make comparisons, and derive actionable business intelligence.

## 1. Functional Requirements

### 1.1 Data Sources & Scope
- **Primary Data**: Harmonized retail data covering UK volume index and US sales value
- **Time Range**: 2023-01 to 2024-06 (18-month period)
- **Data Points**: 33 observations across UK/US markets
- **Key Metrics**: Native values, rebased indices, MoM/YoY growth, rolling averages
- **Update Frequency**: Monthly refresh from processed data pipeline

### 1.2 Core Dashboard Pages

#### 1.2.1 Overview Page
**Purpose**: Executive summary of key retail performance indicators

**KPI Tiles**:
- Latest month values for UK volume index and US sales value
- YoY growth rates (UK: ~2.8%, US: ~2.2% average)
- MoM growth rates with volatility indicators
- 3, 6, 12-month rolling averages
- Data freshness indicators and last update timestamps

**Trend Visualizations**:
- Time series line charts showing 12-18 month historical trends
- Toggle between seasonally adjusted (S) and non-seasonally adjusted data
- Dual-axis charts for UK volume index vs US sales value comparison
- Interactive date range selector (minimum 6 months, maximum full history)

**Key Statistics Panel**:
- UK total growth rate: 3.41%
- US total growth rate: 1.86%
- UK volatility (MoM): 0.22%
- US volatility (MoM): 0.66%
- Cross-correlation coefficient: 0.717 (strong positive correlation)

#### 1.2.2 Comparison Page
**Purpose**: Direct comparison and correlation analysis between UK and US markets

**Comparative Visualizations**:
- Overlay line charts with synchronized time axes
- Correlation scatter plots with trend lines
- Rolling correlation analysis (6-month windows)
- YoY growth rate comparison charts

**Statistical Analysis**:
- Real-time correlation coefficients (Pearson, Spearman, Kendall)
- Lead-lag relationship analysis (UK leads US by 1 month)
- Difference calculations (absolute and percentage)
- Statistical significance indicators

**Rebase Toggle**:
- Option to rebase both series to common starting point (2019-01 = 100)
- Dynamic recalculation of growth rates and comparisons
- Visual alignment for direct trend comparison

#### 1.2.3 Forecasting Page *(Future Enhancement)*
**Purpose**: Display forecast models and predictions with confidence intervals

**Model Selection**:
- Dropdown for Prophet, ARIMA, ETS models
- Horizon selector (6, 12 months)
- Cross-validation settings

**Forecast Visualizations**:
- Historical data + forecast trajectories
- Confidence interval bands (80%, 95%)
- Model performance metrics table
- Backtest results comparison

**Export Capabilities**:
- CSV download of forecast data
- Chart export as PNG/SVG

#### 1.2.4 Anomalies Page *(Future Enhancement)*
**Purpose**: Identify and investigate unusual patterns in retail data

**Anomaly Detection Display**:
- Table of flagged months with Z-scores
- Rule-based anomaly explanations
- Context metrics (preceding trends, economic events)
- Interactive filtering by country, series, date range

**Investigation Tools**:
- Deep-link to specific months in trend charts
- Hover tooltips with detailed context
- Export anomaly reports

#### 1.2.5 Insights Page *(Future Enhancement)*
**Purpose**: LLM-generated narrative summaries and Q&A

**Executive Summary**:
- "This Month in Retail" automated narratives
- Numeric evidence supporting insights
- Caveat flags for data quality issues
- Historical context and comparisons

**Interactive Q&A**:
- Natural language query interface
- Predefined question templates
- Response audit trail
- Export insights as formatted reports

### 1.3 Interactive Features

#### 1.3.1 Filtering & Selection
- **Country Filter**: UK, US, or Both (default: Both)
- **Series Type**: Volume Index (UK), Sales Value (US), Combined view
- **Date Range**: Custom date picker with preset ranges (Last 6M, Last 12M, All)
- **Data Type**: Seasonally Adjusted vs Non-Seasonally Adjusted toggle
- **Metric View**: Native values, Rebased indices, Growth rates

#### 1.3.2 Drill-Down Capabilities
- Click-through from summary KPIs to detailed trend analysis
- Month-specific data inspection via chart interaction
- Tooltip hover information with precise values
- Dynamic chart rescaling based on selection

#### 1.3.3 Export Functions
- CSV/Excel export of filtered data tables
- PNG/PDF export of charts and visualizations
- Executive summary report generation
- Scheduled email reports *(future enhancement)*

## 2. Technical Requirements

### 2.1 Framework Selection: Streamlit
**Justification**:
- Rapid development and deployment for Python-based data applications
- Native support for Plotly interactive charts
- Built-in caching mechanisms for performance
- Strong integration with pandas/numpy data structures
- Active community and extensive documentation
- Suitable for internal stakeholder access

**Alternative Considered**: Gradio for chat interface (future LLM integration)

### 2.2 Performance Requirements
- **Initial Load Time**: < 2 seconds for overview page with sample data
- **Full Data Load**: < 5 seconds for complete 18-month dataset
- **Chart Interaction**: < 500ms response time for filter changes
- **Memory Usage**: < 512MB for typical session
- **Concurrent Users**: Support for 10+ simultaneous users

### 2.3 Data Architecture
- **Primary Source**: `/data/processed/harmonized/fact_retail_harmonized.parquet`
- **Caching Strategy**: `@st.cache_data` for data loading, `@st.cache_resource` for computations
- **Update Mechanism**: Manual refresh or scheduled pipeline triggers
- **Data Validation**: Schema compliance checks on load

### 2.4 UI/UX Standards
- **Responsive Design**: Desktop-first, mobile-friendly layouts
- **Color Scheme**: Professional blue/gray palette with UK/US distinction colors
- **Typography**: Clean, readable fonts with clear hierarchy
- **Navigation**: Left sidebar for controls, main area for content
- **Accessibility**: High contrast mode, alt text for images
- **Loading States**: Progress indicators for data operations

## 3. User Experience Requirements

### 3.1 User Personas
1. **Executive Stakeholder**: Needs high-level KPIs and trend summaries
2. **Business Analyst**: Requires detailed data exploration and export capabilities
3. **Data Scientist**: Wants access to correlation analysis and forecast models
4. **Operations Manager**: Focuses on recent trends and anomaly detection

### 3.2 User Journeys
1. **Quick Status Check**: Overview page → KPI tiles → trend validation
2. **Comparative Analysis**: Comparison page → correlation analysis → insight generation
3. **Detailed Investigation**: Filter selection → drill-down → export findings
4. **Forecast Planning**: Forecast page → model comparison → scenario analysis

### 3.3 Usability Requirements
- **Learning Curve**: < 5 minutes for basic navigation
- **Task Completion**: Key insights accessible within 3 clicks
- **Error Recovery**: Clear error messages with suggested actions
- **Help System**: Contextual tooltips and documentation links

## 4. Security & Compliance Requirements

### 4.1 Data Protection
- No personally identifiable information (PII) displayed
- Aggregated data only (no individual transaction details)
- Secure handling of API keys and credentials
- No sensitive data in UI logs

### 4.2 Access Control
- Internal network access only (initial deployment)
- Basic authentication for production deployment
- User activity logging for audit trails
- Session timeout after 4 hours of inactivity

## 5. Integration Requirements

### 5.1 Data Pipeline Integration
- Automatic detection of new processed data files
- Data freshness indicators on dashboard
- Error handling for missing or corrupted data
- Graceful degradation when forecasts unavailable

### 5.2 Future LLM Integration
- API endpoints for insight generation
- Chat interface preparation (Gradio integration)
- Audit logging for LLM interactions
- Configurable insight templates

## 6. Deployment Requirements

### 6.1 Local Development
- Command: `streamlit run dashboard/app.py`
- Port: 8501 (default Streamlit port)
- Environment: Python 3.11+ with requirements.txt
- Configuration: `/configs/config.yaml` integration

### 6.2 Production Deployment Options
- **Streamlit Community Cloud**: Free tier for public repos
- **Docker Container**: Portable deployment with health checks
- **Internal Infrastructure**: Corporate network deployment
- **Cloud Platforms**: Render, Heroku, or AWS/GCP

### 6.3 Dependencies
- Core: streamlit, plotly, pandas, pyarrow
- Data: numpy, scipy for statistical calculations
- Config: PyYAML for configuration management
- Future: gradio, openai/anthropic for LLM features

## 7. Success Metrics

### 7.1 Technical Performance
- Page load times < 2s for 95% of requests
- Zero data integrity errors
- 99% uptime during business hours
- Memory usage within allocated limits

### 7.2 User Adoption
- Daily active users > 5 (initial target)
- Session duration > 3 minutes average
- Export feature usage > 20% of sessions
- User satisfaction score > 4/5

### 7.3 Business Value
- Reduced time to insights (from hours to minutes)
- Increased data-driven decision making
- Improved understanding of UK-US retail correlations
- Foundation for predictive analytics capabilities

## 8. Risk Mitigation

### 8.1 Data Quality Risks
- **Issue**: Missing or delayed data updates
- **Mitigation**: Data freshness warnings, fallback to cached data
- **Monitoring**: Automated data quality checks

### 8.2 Performance Risks
- **Issue**: Slow chart rendering with full dataset
- **Mitigation**: Data sampling, progressive loading, efficient caching
- **Monitoring**: Real-time performance metrics

### 8.3 User Experience Risks
- **Issue**: Complex interface overwhelming non-technical users
- **Mitigation**: Progressive disclosure, guided tours, preset filters
- **Testing**: User acceptance testing with representative stakeholders

## 9. Implementation Phases

### Phase 1: Core Dashboard (Current Milestone)
- Overview page with KPIs and trends
- Basic comparison functionality
- Export capabilities
- Responsive design implementation

### Phase 2: Advanced Analytics *(Future Milestone)*
- Forecasting integration
- Anomaly detection display
- Enhanced filtering and drill-down

### Phase 3: Intelligence Layer *(Future Milestone)*
- LLM-powered insights
- Natural language query interface
- Automated report generation

## 10. Acceptance Criteria

### 10.1 Functional Acceptance
- [ ] Overview page displays all required KPIs correctly
- [ ] Comparison page shows UK-US correlations accurately
- [ ] All interactive filters work without errors
- [ ] Export functions produce correct data files
- [ ] Charts render properly across different screen sizes

### 10.2 Performance Acceptance
- [ ] Initial load time < 2 seconds
- [ ] Filter changes respond within 500ms
- [ ] No memory leaks during extended usage
- [ ] Graceful handling of data loading errors

### 10.3 User Experience Acceptance
- [ ] Navigation intuitive for non-technical users
- [ ] Tooltips provide helpful context information
- [ ] Error messages clear and actionable
- [ ] Mobile experience functional (basic responsiveness)

---

*Document Version: 1.0*  
*Created: August 11, 2025*  
*Next Review: Post-implementation feedback*