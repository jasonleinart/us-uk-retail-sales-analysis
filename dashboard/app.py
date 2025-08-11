"""
UK vs US Retail Intelligence Dashboard
=====================================

A comprehensive business intelligence dashboard for analyzing UK and US retail trends,
correlations, and forecasting insights.

Author: AI Business Intelligence Assistant
Version: 1.0.0
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime, timedelta
import yaml
from typing import Dict, List, Optional, Tuple

# Configure page layout and theme
st.set_page_config(
    page_title="UK vs US Retail Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://github.com/your-org/business-intelligence',
        'Report a bug': 'https://github.com/your-org/business-intelligence/issues',
        'About': """
        # UK vs US Retail Intelligence Dashboard
        
        **Version:** 1.0.0  
        **Built with:** Streamlit + Plotly  
        **Data Sources:** ONS Retail Sales Index, US Census MRTS  
        
        This dashboard provides comprehensive analysis of retail trends across UK and US markets,
        featuring correlation analysis, growth tracking, and business intelligence insights.
        """
    }
)

# Custom CSS for modern UI design
st.markdown("""
<style>
    /* Import modern fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    /* Global font and spacing */
    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    /* Header styling */
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        color: white;
    }
    
    .main-header h1 {
        margin: 0;
        font-weight: 600;
        font-size: 2.5rem;
    }
    
    .main-header p {
        margin: 0.5rem 0 0 0;
        opacity: 0.9;
        font-size: 1.1rem;
    }
    
    /* KPI Cards */
    .kpi-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e1e5e9;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        text-align: center;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        height: 140px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }
    
    .kpi-value {
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0.5rem 0;
        color: #1f2937;
    }
    
    .kpi-label {
        font-size: 0.875rem;
        color: #6b7280;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    .kpi-change {
        font-size: 0.875rem;
        font-weight: 600;
        margin-top: 0.25rem;
    }
    
    .kpi-change.positive { color: #059669; }
    .kpi-change.negative { color: #dc2626; }
    .kpi-change.neutral { color: #6b7280; }
    
    /* Chart containers */
    .chart-container {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e1e5e9;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        margin-bottom: 1.5rem;
    }
    
    .chart-title {
        font-size: 1.5rem;
        font-weight: 800;
        color: #ffffff;
        background: linear-gradient(135deg, #1f2937 0%, #374151 100%);
        margin-bottom: 1.2rem;
        border-radius: 8px;
        padding: 1rem 1.5rem;
        border-left: 5px solid #3b82f6;
        text-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
        letter-spacing: -0.025em;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background: #f8fafc;
    }
    
    /* Filter section headers */
    .filter-header {
        font-weight: 600;
        color: #374151;
        font-size: 1rem;
        margin-bottom: 0.5rem;
        margin-top: 1rem;
    }
    
    /* Status indicators */
    .status-indicator {
        display: inline-flex;
        align-items: center;
        padding: 0.25rem 0.75rem;
        border-radius: 50px;
        font-size: 0.875rem;
        font-weight: 500;
        margin: 0.25rem 0.25rem 0.25rem 0;
    }
    
    .status-success {
        background: #dcfce7;
        color: #166534;
    }
    
    .status-warning {
        background: #fef3c7;
        color: #92400e;
    }
    
    .status-info {
        background: #dbeafe;
        color: #1e40af;
    }
    
    /* Data freshness indicator */
    .data-freshness {
        background: #f3f4f6;
        padding: 0.75rem;
        border-radius: 8px;
        border-left: 4px solid #3b82f6;
        margin-bottom: 1rem;
        font-size: 0.875rem;
    }
    
    /* Chart text styling for better readability */
    .js-plotly-plot .plotly text {
        fill: #1a1a1a !important;
        font-family: 'Inter', sans-serif !important;
        font-weight: 500 !important;
    }
    
    .js-plotly-plot .plotly .xtick text,
    .js-plotly-plot .plotly .ytick text {
        fill: #374151 !important;
        font-size: 12px !important;
        font-weight: 500 !important;
    }
    
    .js-plotly-plot .plotly .gtitle text {
        fill: #111827 !important;
        font-size: 18px !important;
        font-weight: 700 !important;
    }
    
    .js-plotly-plot .plotly .xtitle text,
    .js-plotly-plot .plotly .ytitle text {
        fill: #1f2937 !important;
        font-size: 14px !important;
        font-weight: 600 !important;
    }
    
    /* Legend styling */
    .js-plotly-plot .plotly .legend text {
        fill: #374151 !important;
        font-size: 12px !important;
        font-weight: 500 !important;
    }
    
    /* Annotations styling */
    .js-plotly-plot .plotly .annotation text {
        fill: #1f2937 !important;
        font-weight: 500 !important;
    }
    
    /* Responsive adjustments */
    @media (max-width: 768px) {
        .main-header h1 {
            font-size: 2rem;
        }
        .kpi-value {
            font-size: 2rem;
        }
        .kpi-card {
            height: 120px;
        }
    }
</style>
""", unsafe_allow_html=True)

# =============================================================================
# DATA SERVICES INTEGRATION
# =============================================================================

# Import data services
from services import RetailDataService, DataQualityService, ForecastDataService, CacheManager
from components.kpis import KPICalculator, KPIDisplayManager
from components.charts import TrendChartBuilder, CorrelationChartBuilder, GrowthChartBuilder

# Initialize services
@st.cache_resource
def initialize_services():
    """Initialize data services with caching"""
    cache_manager = CacheManager(max_memory_mb=256)
    data_service = RetailDataService()
    quality_service = DataQualityService(data_service)
    forecast_service = ForecastDataService()
    
    return {
        'cache_manager': cache_manager,
        'data_service': data_service,
        'quality_service': quality_service,
        'forecast_service': forecast_service
    }

def get_services():
    """Get initialized services"""
    return initialize_services()

@st.cache_data(ttl=1800)  # 30-minute cache
def load_harmonized_data(outlier_treatment: str = "flag_only") -> pd.DataFrame:
    """Load harmonized retail data using data service"""
    services = get_services()
    return services['data_service'].get_harmonized_data(outlier_treatment)

def get_data_status():
    """Get data status (caching disabled for now due to serialization issues)"""
    services = get_services()
    return services['data_service'].get_data_status()

@st.cache_data(ttl=3600)  # 1-hour cache  
def get_forecast_summary():
    """Get forecast summary with caching"""
    services = get_services()
    return services['forecast_service'].get_forecast_summary()

def get_quality_report():
    """Get quality report (caching disabled for now due to serialization issues)"""
    services = get_services()
    return services['quality_service'].get_quality_report()

# =============================================================================
# UI COMPONENTS
# =============================================================================

def render_header():
    """Render the main dashboard header"""
    st.markdown("""
    <div class="main-header">
        <h1>🛍️ UK vs US Retail Intelligence</h1>
        <p>Comprehensive analysis of retail trends, correlations, and business insights across UK and US markets</p>
    </div>
    """, unsafe_allow_html=True)

def render_data_freshness():
    """Render comprehensive data status indicator"""
    services = get_services()
    
    # Get data status from cached services
    data_status = get_data_status()
    data_summary = services['data_service'].get_data_summary()
    forecast_summary = get_forecast_summary()
    
    # Determine overall status
    harmonized_status = data_status.get('harmonized_flag_only', None)
    if harmonized_status and harmonized_status.available:
        days_old = (datetime.now() - harmonized_status.last_updated).days if harmonized_status.last_updated else 999
        
        if days_old <= 7:
            status_class = "status-success"
            status_text = f"✅ Data is current (updated {days_old} days ago)"
        elif days_old <= 30:
            status_class = "status-warning" 
            status_text = f"⚠️ Data is {days_old} days old"
        else:
            status_class = "status-info"
            status_text = f"ℹ️ Data is {days_old} days old"
    else:
        status_class = "status-warning"
        status_text = "⚠️ No data available"
        days_old = 999
    
    # Additional status indicators
    status_indicators = []
    
    # Forecast availability
    if forecast_summary.get('forecasts_available', False):
        status_indicators.append("🔮 Forecasts Available")
    
    # Data quality score
    if hasattr(data_summary, 'completeness') and data_summary.completeness:
        quality_score = data_summary.completeness
        if quality_score >= 0.9:
            status_indicators.append("🎯 High Quality Data")
        elif quality_score >= 0.7:
            status_indicators.append("⚠️ Moderate Quality Data")
        else:
            status_indicators.append("❗ Data Quality Issues")
    
    st.markdown(f"""
    <div class="data-freshness">
        <div class="status-indicator {status_class}">
            {status_text}
        </div>
        <div style="margin-top: 0.5rem; color: #6b7280;">
            <strong>Dataset:</strong> {data_summary.records if hasattr(data_summary, 'records') else 0} observations | 
            <strong>Latest:</strong> {data_summary.date_range[1] if hasattr(data_summary, 'date_range') else 'Unknown'}
            {' | '.join([''] + status_indicators) if status_indicators else ''}
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_kpi_card(title: str, value: str, change: Optional[str] = None, change_type: str = "neutral"):
    """Render a KPI card with modern styling"""
    change_class = f"kpi-change {change_type}" if change else ""
    change_html = f'<div class="{change_class}">{change}</div>' if change else ""
    
    return f"""
    <div class="kpi-card">
        <div class="kpi-label">{title}</div>
        <div class="kpi-value">{value}</div>
        {change_html}
    </div>
    """

def render_kpi_section():
    """Render the main KPI section using advanced KPI services"""
    services = get_services()
    df = load_harmonized_data()
    
    if df.empty:
        st.warning("⚠️ No data available for KPI calculation")
        return
    
    # Use advanced KPI calculator
    kpi_calculator = KPICalculator(df)
    comprehensive_kpis = kpi_calculator.calculate_comprehensive_kpis()
    
    # Use KPI display manager
    kpi_display = KPIDisplayManager(comprehensive_kpis)
    
    st.markdown('<div class="chart-title">📊 Key Performance Indicators</div>', unsafe_allow_html=True)
    
    # Render executive summary KPIs
    kpi_display.render_executive_summary()
    
    # Add forecast performance if available
    forecast_summary = get_forecast_summary()
    if forecast_summary.get('forecasts_available', False):
        st.markdown("---")
        render_forecast_performance_summary(forecast_summary)
    
    # Render detailed metrics in expandable sections
    kpi_display.render_detailed_metrics()

def render_forecast_performance_summary(forecast_summary: Dict):
    """Render forecast performance summary"""
    st.markdown('<div class="chart-title">🔮 Forecast Model Performance</div>', unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        models_count = forecast_summary.get('models_evaluated', 0)
        st.markdown(render_kpi_card("Models Evaluated", str(models_count), "🤖 Algorithms", "info"), unsafe_allow_html=True)
    
    with col2:
        series_count = forecast_summary.get('series_forecasted', 0)
        st.markdown(render_kpi_card("Series Forecasted", str(series_count), "📈 Time Series", "info"), unsafe_allow_html=True)
    
    with col3:
        avg_mape = forecast_summary.get('average_performance', {}).get('mape', 0)
        mape_str = f"{avg_mape:.1%}" if avg_mape else "N/A"
        mape_trend = "positive" if avg_mape < 0.1 else "warning" if avg_mape < 0.2 else "negative"
        st.markdown(render_kpi_card("Avg Forecast Error", mape_str, "📊 MAPE", mape_trend), unsafe_allow_html=True)
    
    with col4:
        avg_coverage = forecast_summary.get('average_performance', {}).get('coverage', 0)
        coverage_str = f"{avg_coverage:.1%}" if avg_coverage else "N/A"
        coverage_trend = "positive" if avg_coverage > 0.8 else "warning" if avg_coverage > 0.6 else "negative"
        st.markdown(render_kpi_card("CI Coverage", coverage_str, "🎯 Accuracy", coverage_trend), unsafe_allow_html=True)
    
    # Best models summary
    best_models = forecast_summary.get('best_models', {})
    if best_models:
        with st.expander("🏆 Best Performing Models", expanded=False):
            for series, model in best_models.items():
                st.write(f"**{series}**: {model}")

def create_trend_chart(df: pd.DataFrame, selected_countries: List[str], selected_metric: str) -> go.Figure:
    """Create the main trend chart using TrendChartBuilder"""
    chart_builder = TrendChartBuilder(df)
    
    value_col = 'value_rebased' if selected_metric == 'Rebased Values' else 'value_native'
    use_secondary = selected_metric == 'Native Values'
    
    fig = chart_builder.create_multi_series_trend(
        countries=selected_countries,
        value_column=value_col,
        show_secondary_axis=use_secondary
    )
    
    # Add trend lines if requested
    chart_builder.add_trend_lines(show_trend=True)
    
    return fig

def create_correlation_chart(df: pd.DataFrame) -> go.Figure:
    """Create correlation analysis chart using CorrelationChartBuilder"""
    chart_builder = CorrelationChartBuilder(df)
    return chart_builder.create_scatter_correlation(include_timeline=True)

def create_growth_comparison_chart(df: pd.DataFrame) -> go.Figure:
    """Create YoY growth comparison chart using GrowthChartBuilder"""
    chart_builder = GrowthChartBuilder(df)
    return chart_builder.create_growth_comparison(growth_type='yoy_pct')

# =============================================================================
# SIDEBAR FILTERS
# =============================================================================

def render_sidebar_filters(df: pd.DataFrame):
    """Render the sidebar filter controls with enhanced options"""
    services = get_services()
    
    st.sidebar.markdown("## 🎛️ Dashboard Controls")
    
    # Data source selection
    st.sidebar.markdown("### 📊 Data Source")
    
    # Outlier treatment selection
    outlier_treatment = st.sidebar.selectbox(
        "Outlier Treatment",
        options=["flag_only", "interpolate", "winsorize", "original"],
        index=0,
        key="outlier_treatment_selector",
        help="""
        - **Flag Only**: Keep outliers but flag them
        - **Interpolate**: Replace outliers with interpolated values
        - **Winsorize**: Cap outliers at percentile thresholds
        - **Original**: Use raw harmonized data
        """
    )
    
    # Data status overview
    data_status = get_data_status()
    available_variants = [k for k, v in data_status.items() if k.startswith('harmonized_') and v.available]
    
    if available_variants:
        st.sidebar.success(f"✅ {len(available_variants)} data variants available")
    else:
        st.sidebar.error("❌ No harmonized data available")
    
    # Dynamic data overview based on current selection
    if not df.empty:
        st.sidebar.info(f"""
        **Date Range:** {df['period'].min().strftime('%b %Y')} - {df['period'].max().strftime('%b %Y')}  
        **Countries:** {', '.join(df['country'].unique())}  
        **Records:** {len(df)} observations  
        **Quality Score:** {services['data_service']._calculate_data_quality_score(df):.1%}
        """)
    
    # Filter controls
    st.sidebar.markdown("### 🔍 Analysis Filters")
    
    # Country selection
    available_countries = df['country'].unique().tolist() if not df.empty else ['UK', 'US']
    selected_countries = st.sidebar.multiselect(
        "Select Countries",
        options=available_countries,
        default=available_countries,
        help="Choose which countries to display in the analysis"
    )
    
    # Date range selection
    if not df.empty:
        min_date = df['period'].min().date()
        max_date = df['period'].max().date()
        
        date_range = st.sidebar.date_input(
            "Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            help="Select the time period for analysis"
        )
    else:
        date_range = None
        selected_countries = []
    
    # Value type selection
    value_type = st.sidebar.radio(
        "Value Type",
        options=["Native Values", "Rebased Values"],
        help="Native: Original data units | Rebased: Normalized to common base (2019=100)"
    )
    
    # View options
    st.sidebar.markdown("### 📈 Visualization Options")
    
    show_correlation = st.sidebar.checkbox(
        "Show Correlation Analysis",
        value=True,
        help="Display UK-US correlation scatter plot"
    )
    
    show_growth_comparison = st.sidebar.checkbox(
        "Show Growth Comparison",
        value=True,
        help="Display YoY growth rate comparison"
    )
    
    show_trend_lines = st.sidebar.checkbox(
        "Show Trend Lines",
        value=True,
        help="Add polynomial trend lines to time series charts"
    )
    
    # Advanced options
    with st.sidebar.expander("🔧 Advanced Options"):
        chart_theme = st.selectbox(
            "Chart Theme",
            options=["Default", "Dark Mode", "High Contrast"],
            help="Choose visual theme for charts"
        )
        
        export_format = st.selectbox(
            "Export Format",
            options=["CSV", "Excel", "Parquet"],
            help="Preferred format for data exports"
        )
    
    # Forecast options (if available)
    forecast_summary = get_forecast_summary()
    if forecast_summary.get('forecasts_available', False):
        st.sidebar.markdown("### 🔮 Forecast Options")
        
        show_forecast_performance = st.sidebar.checkbox(
            "Show Model Performance",
            value=True,
            help="Display forecast model evaluation metrics"
        )
        
        best_models = forecast_summary.get('best_models', {})
        if best_models:
            selected_model = st.sidebar.selectbox(
                "Model Selection",
                options=list(set(best_models.values())),
                help="Choose forecasting model for predictions"
            )
        else:
            selected_model = None
            show_forecast_performance = False
    else:
        show_forecast_performance = False
        selected_model = None
        
        # Coming soon section
        st.sidebar.markdown("### 🚀 Coming Soon")
        st.sidebar.info("""
        🔮 **Forecasting Models**  
        📊 **Advanced Anomaly Detection**  
        🤖 **AI-Powered Insights**  
        💬 **Natural Language Queries**
        """)
    
    # Data quality insights
    st.sidebar.markdown("### 📊 Data Health")
    
    quality_report = get_quality_report()
    overall_score = quality_report.get('overall_score', 0)
    
    if overall_score >= 0.8:
        quality_status = "🟢 Excellent"
        quality_color = "success"
    elif overall_score >= 0.6:
        quality_status = "🟡 Good"
        quality_color = "warning"
    else:
        quality_status = "🔴 Needs Attention"
        quality_color = "error"
    
    st.sidebar.markdown(f"**Quality Score:** {quality_status} ({overall_score:.1%})")
    
    # Show critical issues if any
    issues = quality_report.get('issues', [])
    critical_issues = [issue for issue in issues if issue.get('severity') == 'critical']
    
    if critical_issues:
        with st.sidebar.expander("⚠️ Data Issues", expanded=True):
            for issue in critical_issues[:3]:  # Show top 3 critical issues
                st.warning(f"**{issue['type']}**: {issue['description']}")
    
    return {
        'outlier_treatment': outlier_treatment,
        'countries': selected_countries,
        'date_range': date_range,
        'value_type': value_type,
        'show_correlation': show_correlation,
        'show_growth_comparison': show_growth_comparison,
        'show_trend_lines': show_trend_lines,
        'show_forecast_performance': show_forecast_performance,
        'selected_model': selected_model,
        'chart_theme': chart_theme if 'chart_theme' in locals() else 'Default',
        'export_format': export_format if 'export_format' in locals() else 'CSV'
    }

# =============================================================================
# MAIN APPLICATION
# =============================================================================

def main():
    """Main dashboard application with integrated data services"""
    
    # Render header
    render_header()
    
    # Initialize services
    services = get_services()
    
    # Load data with default outlier treatment first
    df = load_harmonized_data("flag_only")
    
    if df.empty:
        st.error("""
        ## ⚠️ No Data Available
        
        The dashboard cannot load harmonized data.
        
        **Please check:**
        1. The data processing pipeline has been run successfully
        2. Outlier analysis has been completed
        3. The data files exist in the expected location
        
        **Next Steps:**
        - Run `python scripts/build_processed.py` to generate harmonized data
        - Run outlier analysis: `python scripts/run_outlier_analysis.py`
        - Check the processing logs for any errors
        """)
        
        # Show available data status
        data_status = get_data_status()
        with st.expander("📊 Data Availability Status"):
            for variant, status in data_status.items():
                if variant.startswith('harmonized_'):
                    status_icon = "✅" if status.available else "❌"
                    st.write(f"{status_icon} **{variant}**: {status.records_count} records")
                    if status.error_message:
                        st.write(f"   Error: {status.error_message}")
        
        return
    
    # Render data freshness indicator
    render_data_freshness()
    
    # Render sidebar filters with actual data
    filters = render_sidebar_filters(df)
    
    # Reload data if user changed outlier treatment
    if filters['outlier_treatment'] != "flag_only":
        df = load_harmonized_data(filters['outlier_treatment'])
    
    # Apply filters to data
    filtered_df = df.copy()
    
    if filters['countries']:
        filtered_df = filtered_df[filtered_df['country'].isin(filters['countries'])]
    
    if filters['date_range'] and len(filters['date_range']) == 2:
        start_date, end_date = filters['date_range']
        filtered_df = filtered_df[
            (filtered_df['period'].dt.date >= start_date) &
            (filtered_df['period'].dt.date <= end_date)
        ]
    
    # Render KPI section with filtered data
    render_kpi_section()
    
    # Main content area
    st.markdown("---")
    
    # Primary trend chart
    st.markdown('<div class="chart-title">📈 Retail Trends Over Time</div>', unsafe_allow_html=True)
    
    if not filtered_df.empty and filters['countries']:
        trend_chart = create_trend_chart(filtered_df, filters['countries'], filters['value_type'])
        st.plotly_chart(trend_chart, use_container_width=True, config={'displayModeBar': True})
        
        # Export options - only use columns if we have content for both
        has_export = True
        has_forecast_info = filters.get('show_forecast_performance', False) and filters.get('selected_model')
        
        if has_export and has_forecast_info:
            col1, col2 = st.columns([1, 2])
            with col1:
                if st.button("📥 Export Trend Data"):
                    export_df = filtered_df[['period', 'country', 'value_native', 'value_rebased', 'yoy_pct', 'mom_pct']]
                    
                    if filters['export_format'] == 'Excel':
                        # Note: Would need openpyxl installed
                        csv_data = export_df.to_csv(index=False)
                        st.download_button(
                            label="Download Excel",
                            data=csv_data,
                            file_name=f"retail_trends_{datetime.now().strftime('%Y%m%d')}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )
                    elif filters['export_format'] == 'Parquet':
                        parquet_data = export_df.to_parquet(index=False)
                        st.download_button(
                            label="Download Parquet", 
                            data=parquet_data,
                            file_name=f"retail_trends_{datetime.now().strftime('%Y%m%d')}.parquet",
                            mime="application/octet-stream"
                        )
                    else:  # CSV
                        csv_data = export_df.to_csv(index=False)
                        st.download_button(
                            label="Download CSV",
                            data=csv_data,
                            file_name=f"retail_trends_{datetime.now().strftime('%Y%m%d')}.csv",
                            mime="text/csv"
                        )
            
            with col2:
                st.info(f"🔮 Using {filters['selected_model']} model")
        
        elif has_export:
            # Only export button
            if st.button("📥 Export Trend Data"):
                export_df = filtered_df[['period', 'country', 'value_native', 'value_rebased', 'yoy_pct', 'mom_pct']]
                
                if filters['export_format'] == 'Excel':
                    csv_data = export_df.to_csv(index=False)
                    st.download_button(
                        label="Download Excel",
                        data=csv_data,
                        file_name=f"retail_trends_{datetime.now().strftime('%Y%m%d')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
                elif filters['export_format'] == 'Parquet':
                    parquet_data = export_df.to_parquet(index=False)
                    st.download_button(
                        label="Download Parquet", 
                        data=parquet_data,
                        file_name=f"retail_trends_{datetime.now().strftime('%Y%m%d')}.parquet",
                        mime="application/octet-stream"
                    )
                else:  # CSV
                    csv_data = export_df.to_csv(index=False)
                    st.download_button(
                        label="Download CSV",
                        data=csv_data,
                        file_name=f"retail_trends_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv"
                    )
        
        elif has_forecast_info:
            # Only forecast info
            st.info(f"🔮 Using {filters['selected_model']} model")
        
    else:
        st.info("Please select at least one country to display the trend chart.")
    
    # Secondary charts - only create columns if both charts will be shown
    show_correlation = filters['show_correlation'] and len(filters['countries']) > 1
    show_growth = filters['show_growth_comparison']
    
    if show_correlation and show_growth:
        # Both charts - use two columns
        col1, col2 = st.columns(2)
        
        # Correlation analysis
        with col1:
            st.markdown('<div class="chart-title">🔗 Correlation Analysis</div>', unsafe_allow_html=True)
            
            corr_chart = create_correlation_chart(filtered_df)
            st.plotly_chart(corr_chart, use_container_width=True)
        
        # Growth comparison
        with col2:
            st.markdown('<div class="chart-title">📊 Growth Rate Comparison</div>', unsafe_allow_html=True)
            
            # Add data availability note
            uk_latest = filtered_df[filtered_df['country'] == 'UK']['period'].max()
            us_latest = filtered_df[filtered_df['country'] == 'US']['period'].max()
            
            if uk_latest != us_latest:
                if uk_latest < us_latest:
                    st.info(f"ℹ️ UK data through {uk_latest.strftime('%b %Y')}, US through {us_latest.strftime('%b %Y')}")
                else:
                    st.info(f"ℹ️ US data through {us_latest.strftime('%b %Y')}, UK through {uk_latest.strftime('%b %Y')}")
            
            growth_chart = create_growth_comparison_chart(filtered_df)
            st.plotly_chart(growth_chart, use_container_width=True)
    
    elif show_correlation:
        # Only correlation chart - use full width
        st.markdown('<div class="chart-title">🔗 Correlation Analysis</div>', unsafe_allow_html=True)
        
        corr_chart = create_correlation_chart(filtered_df)
        st.plotly_chart(corr_chart, use_container_width=True)
    
    elif show_growth:
        # Only growth chart - use full width
        st.markdown('<div class="chart-title">📊 Growth Rate Comparison</div>', unsafe_allow_html=True)
        
        # Add data availability note
        uk_latest = filtered_df[filtered_df['country'] == 'UK']['period'].max()
        us_latest = filtered_df[filtered_df['country'] == 'US']['period'].max()
        
        if uk_latest != us_latest:
            if uk_latest < us_latest:
                st.info(f"ℹ️ **Data Availability Note:** UK data through {uk_latest.strftime('%b %Y')}, US data through {us_latest.strftime('%b %Y')}. Missing UK bars indicate data not yet available.")
            else:
                st.info(f"ℹ️ **Data Availability Note:** US data through {us_latest.strftime('%b %Y')}, UK data through {uk_latest.strftime('%b %Y')}. Missing US bars indicate data not yet available.")
        
        growth_chart = create_growth_comparison_chart(filtered_df)
        st.plotly_chart(growth_chart, use_container_width=True)
    
    # Forecast model performance section (if available)
    if filters.get('show_forecast_performance', False):
        st.markdown("---")
        render_forecast_model_comparison()
    
    # Data quality report section
    if st.sidebar.button("📊 View Data Quality Report"):
        render_data_quality_report()
    
    # Footer with enhanced information
    st.markdown("---")
    
    # Get cache statistics for footer
    cache_stats = services['cache_manager'].get_stats()
    
    st.markdown(f"""
    <div style="text-align: center; color: #6b7280; padding: 1rem;">
        <p><strong>UK vs US Retail Intelligence Dashboard</strong> | Built with Streamlit & Plotly</p>
        <p>Data Sources: ONS Retail Sales Index, US Census Monthly Retail Trade Survey</p>
        <p>Outlier Treatment: <strong>{filters['outlier_treatment'].title()}</strong> | 
           Cache Hit Rate: <strong>{cache_stats.hit_rate:.1%}</strong> | 
           Data Quality: <strong>{get_quality_report().get('overall_score', 0):.1%}</strong></p>
        <p>Last Updated: {datetime.now().strftime("%B %d, %Y at %H:%M UTC")}</p>
    </div>
    """, unsafe_allow_html=True)

def render_forecast_model_comparison():
    """Render forecast model performance comparison"""
    st.markdown('<div class="chart-title">🤖 Model Performance Comparison</div>', unsafe_allow_html=True)
    
    services = get_services()
    model_performance = services['forecast_service'].get_model_performance()
    
    if not model_performance:
        st.info("No forecast model performance data available yet.")
        return
    
    # Create comparison DataFrame
    perf_data = []
    for perf in model_performance:
        perf_data.append({
            'Model': perf.model_name,
            'Series': perf.series_name,
            'MAPE': f"{perf.mape:.3f}",
            'RMSE': f"{perf.rmse:.2f}",
            'Coverage': f"{perf.coverage:.1%}",
            'Splits': perf.n_splits,
            'Score': f"{perf.avg_score:.3f}"
        })
    
    perf_df = pd.DataFrame(perf_data)
    st.dataframe(perf_df, use_container_width=True)

def render_data_quality_report():
    """Render comprehensive data quality report"""
    st.markdown("## 📊 Data Quality Report")
    
    services = get_services()
    quality_report = get_quality_report()
    
    # Overall quality score
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Overall Quality", f"{quality_report.get('overall_score', 0):.1%}")
    with col2:
        st.metric("Total Records", f"{quality_report.get('record_count', 0):,}")
    with col3:
        freshness = quality_report.get('freshness', {})
        st.metric("Data Freshness", freshness.get('status', 'unknown').title())
    
    # Issues and recommendations
    issues = quality_report.get('issues', [])
    if issues:
        st.subheader("⚠️ Data Quality Issues")
        for issue in issues:
            severity_icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(issue.get('severity', 'low'), "ℹ️")
            st.write(f"{severity_icon} **{issue.get('type', 'Unknown')}**: {issue.get('description', 'No description')}")
    
    recommendations = quality_report.get('recommendations', [])
    if recommendations:
        st.subheader("💡 Recommendations")
        for rec in recommendations:
            st.write(f"• {rec}")

if __name__ == "__main__":
    main()