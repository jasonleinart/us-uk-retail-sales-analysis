"""
KPI Components for UK vs US Retail Intelligence Dashboard
========================================================

This module provides sophisticated KPI calculation and display components
following modern dashboard design principles.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import streamlit as st

class KPICalculator:
    """Advanced KPI calculation engine for retail intelligence"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.latest_period = df['period'].max() if not df.empty else None
        
    def calculate_comprehensive_kpis(self) -> Dict[str, Any]:
        """Calculate comprehensive KPI suite"""
        if self.df.empty:
            return self._get_empty_kpis()
            
        kpis = {}
        
        # Basic KPIs for each country
        for country in ['UK', 'US']:
            country_kpis = self._calculate_country_kpis(country)
            kpis.update({f"{country.lower()}_{k}": v for k, v in country_kpis.items()})
        
        # Cross-country KPIs
        cross_kpis = self._calculate_cross_country_kpis()
        kpis.update(cross_kpis)
        
        # Data quality KPIs
        quality_kpis = self._calculate_data_quality_kpis()
        kpis.update(quality_kpis)
        
        return kpis
    
    def _calculate_country_kpis(self, country: str) -> Dict[str, Any]:
        """Calculate KPIs for a specific country"""
        country_data = self.df[self.df['country'] == country].sort_values('period')
        
        if country_data.empty:
            return self._get_empty_country_kpis()
        
        latest = country_data.iloc[-1]
        
        kpis = {
            # Current values
            'latest_value': latest['value_native'],
            'latest_period': latest['period'],
            'series_kind': latest['series_kind'],
            'unit': latest['unit'],
            
            # Growth rates
            'yoy_growth': latest['yoy_pct'] if pd.notna(latest['yoy_pct']) else None,
            'mom_growth': latest['mom_pct'] if pd.notna(latest['mom_pct']) else None,
            'qoq_growth': self._calculate_qoq_growth(country_data),
            
            # Rolling averages
            'rolling_3m': latest['rolling_3m'] if pd.notna(latest['rolling_3m']) else None,
            'rolling_6m': latest['rolling_6m'] if pd.notna(latest['rolling_6m']) else None,
            'rolling_12m': latest['rolling_12m'] if pd.notna(latest['rolling_12m']) else None,
            
            # Trend analysis
            'trend_direction': self._calculate_trend_direction(country_data),
            'trend_strength': self._calculate_trend_strength(country_data),
            'growth_acceleration': self._calculate_growth_acceleration(country_data),
            
            # Volatility measures
            'mom_volatility': self._calculate_volatility(country_data, 'mom_pct'),
            'yoy_volatility': self._calculate_volatility(country_data, 'yoy_pct'),
            
            # Performance metrics
            'total_growth': self._calculate_total_growth(country_data),
            'avg_monthly_growth': self._calculate_avg_monthly_growth(country_data),
            'peak_value': country_data['value_native'].max(),
            'trough_value': country_data['value_native'].min(),
            
            # Data coverage
            'data_points': len(country_data),
            'missing_yoy_count': country_data['yoy_pct'].isna().sum(),
            'coverage_months': self._calculate_coverage_months(country_data)
        }
        
        return kpis
    
    def _calculate_cross_country_kpis(self) -> Dict[str, Any]:
        """Calculate cross-country comparative KPIs"""
        uk_data = self.df[self.df['country'] == 'UK'][['period', 'value_native']].rename(
            columns={'value_native': 'uk_value'}
        )
        us_data = self.df[self.df['country'] == 'US'][['period', 'value_native']].rename(
            columns={'value_native': 'us_value'}
        )
        
        merged = pd.merge(uk_data, us_data, on='period', how='inner')
        
        if len(merged) < 3:
            return {'correlation': None, 'lead_lag': None}
        
        kpis = {
            'correlation': merged[['uk_value', 'us_value']].corr().iloc[0, 1],
            'correlation_strength': self._interpret_correlation_strength(merged),
            'lead_lag_relationship': self._calculate_lead_lag(merged),
            'convergence_trend': self._calculate_convergence_trend(merged),
            'relative_performance': self._calculate_relative_performance(),
            'synchronized_periods': self._count_synchronized_periods(merged)
        }
        
        return kpis
    
    def _calculate_data_quality_kpis(self) -> Dict[str, Any]:
        """Calculate data quality and freshness KPIs"""
        return {
            'last_updated': self.latest_period,
            'total_observations': len(self.df),
            'data_freshness_days': (datetime.now() - self.latest_period).days if self.latest_period else None,
            'completeness_score': self._calculate_completeness_score(),
            'quality_score': self._calculate_overall_quality_score(),
            'countries_available': list(self.df['country'].unique()),
            'date_range_months': self._calculate_date_range_months()
        }
    
    def _calculate_qoq_growth(self, country_data: pd.DataFrame) -> Optional[float]:
        """Calculate quarter-over-quarter growth"""
        if len(country_data) < 4:
            return None
        
        # Get last two quarters (approximated as 3-month periods)
        current_quarter = country_data.tail(3)['value_native'].mean()
        previous_quarter = country_data.iloc[-6:-3]['value_native'].mean() if len(country_data) >= 6 else None
        
        if previous_quarter and previous_quarter != 0:
            return (current_quarter - previous_quarter) / previous_quarter
        
        return None
    
    def _calculate_trend_direction(self, country_data: pd.DataFrame) -> str:
        """Determine overall trend direction"""
        if len(country_data) < 3:
            return "insufficient_data"
        
        # Use linear regression to determine trend
        x = np.arange(len(country_data))
        y = country_data['value_native'].values
        slope = np.polyfit(x, y, 1)[0]
        
        if slope > 0.1:
            return "increasing"
        elif slope < -0.1:
            return "decreasing"
        else:
            return "stable"
    
    def _calculate_trend_strength(self, country_data: pd.DataFrame) -> Optional[float]:
        """Calculate strength of trend (R-squared of linear fit)"""
        if len(country_data) < 3:
            return None
        
        x = np.arange(len(country_data))
        y = country_data['value_native'].values
        
        # Calculate R-squared
        correlation = np.corrcoef(x, y)[0, 1]
        return correlation ** 2 if not np.isnan(correlation) else None
    
    def _calculate_growth_acceleration(self, country_data: pd.DataFrame) -> Optional[str]:
        """Determine if growth is accelerating or decelerating"""
        if len(country_data) < 6:
            return None
        
        recent_growth = country_data.tail(3)['mom_pct'].mean()
        previous_growth = country_data.iloc[-6:-3]['mom_pct'].mean()
        
        if pd.isna(recent_growth) or pd.isna(previous_growth):
            return None
        
        if recent_growth > previous_growth * 1.1:
            return "accelerating"
        elif recent_growth < previous_growth * 0.9:
            return "decelerating"
        else:
            return "stable"
    
    def _calculate_volatility(self, country_data: pd.DataFrame, column: str, window: int = 6) -> Optional[float]:
        """Calculate rolling volatility"""
        if len(country_data) < window:
            return None
        
        return country_data[column].rolling(window=window).std().iloc[-1] if column in country_data.columns else None
    
    def _calculate_total_growth(self, country_data: pd.DataFrame) -> Optional[float]:
        """Calculate total growth over the entire period"""
        if len(country_data) < 2:
            return None
        
        first_value = country_data.iloc[0]['value_native']
        last_value = country_data.iloc[-1]['value_native']
        
        if first_value != 0:
            return (last_value - first_value) / first_value
        
        return None
    
    def _calculate_avg_monthly_growth(self, country_data: pd.DataFrame) -> Optional[float]:
        """Calculate average monthly growth rate"""
        valid_growth = country_data['mom_pct'].dropna()
        return valid_growth.mean() if not valid_growth.empty else None
    
    def _calculate_coverage_months(self, country_data: pd.DataFrame) -> int:
        """Calculate number of months covered by data"""
        if country_data.empty:
            return 0
        
        start_date = country_data['period'].min()
        end_date = country_data['period'].max()
        
        return ((end_date - start_date).days // 30) + 1
    
    def _interpret_correlation_strength(self, merged_data: pd.DataFrame) -> str:
        """Interpret correlation coefficient strength"""
        corr = merged_data[['uk_value', 'us_value']].corr().iloc[0, 1]
        
        if abs(corr) >= 0.8:
            return "very_strong"
        elif abs(corr) >= 0.6:
            return "strong"
        elif abs(corr) >= 0.4:
            return "moderate"
        elif abs(corr) >= 0.2:
            return "weak"
        else:
            return "very_weak"
    
    def _calculate_lead_lag(self, merged_data: pd.DataFrame) -> Dict[str, Any]:
        """Calculate lead-lag relationship between UK and US"""
        if len(merged_data) < 6:
            return {"relationship": "insufficient_data", "lag": None, "correlation": None}
        
        max_corr = 0
        best_lag = 0
        
        # Test lags from -3 to +3 months
        for lag in range(-3, 4):
            if lag == 0:
                corr = merged_data[['uk_value', 'us_value']].corr().iloc[0, 1]
            else:
                shifted_data = merged_data.copy()
                if lag > 0:
                    shifted_data['us_value'] = shifted_data['us_value'].shift(lag)
                else:
                    shifted_data['uk_value'] = shifted_data['uk_value'].shift(-lag)
                
                shifted_data = shifted_data.dropna()
                if len(shifted_data) > 3:
                    corr = shifted_data[['uk_value', 'us_value']].corr().iloc[0, 1]
                else:
                    continue
            
            if abs(corr) > abs(max_corr):
                max_corr = corr
                best_lag = lag
        
        if best_lag > 0:
            relationship = f"uk_leads_by_{best_lag}_months"
        elif best_lag < 0:
            relationship = f"us_leads_by_{abs(best_lag)}_months"
        else:
            relationship = "synchronized"
        
        return {
            "relationship": relationship,
            "lag": best_lag,
            "correlation": max_corr
        }
    
    def _calculate_convergence_trend(self, merged_data: pd.DataFrame) -> str:
        """Determine if UK and US values are converging or diverging"""
        if len(merged_data) < 6:
            return "insufficient_data"
        
        # Calculate rolling difference
        merged_data['difference'] = abs(merged_data['uk_value'] - merged_data['us_value'])
        
        # Compare recent vs historical differences
        recent_avg = merged_data.tail(3)['difference'].mean()
        historical_avg = merged_data.head(3)['difference'].mean()
        
        if recent_avg < historical_avg * 0.9:
            return "converging"
        elif recent_avg > historical_avg * 1.1:
            return "diverging"
        else:
            return "stable"
    
    def _calculate_relative_performance(self) -> Dict[str, Any]:
        """Calculate relative performance between UK and US"""
        uk_growth = self._get_country_growth('UK')
        us_growth = self._get_country_growth('US')
        
        if uk_growth is None or us_growth is None:
            return {"leader": None, "performance_gap": None}
        
        if uk_growth > us_growth:
            return {"leader": "UK", "performance_gap": uk_growth - us_growth}
        elif us_growth > uk_growth:
            return {"leader": "US", "performance_gap": us_growth - uk_growth}
        else:
            return {"leader": "tied", "performance_gap": 0}
    
    def _count_synchronized_periods(self, merged_data: pd.DataFrame) -> int:
        """Count periods where both countries moved in the same direction"""
        if len(merged_data) < 2:
            return 0
        
        uk_changes = merged_data['uk_value'].diff() > 0
        us_changes = merged_data['us_value'].diff() > 0
        
        synchronized = (uk_changes == us_changes).sum()
        return synchronized
    
    def _calculate_completeness_score(self) -> float:
        """Calculate overall data completeness score"""
        if self.df.empty:
            return 0.0
        
        total_fields = len(['value_native', 'yoy_pct', 'mom_pct', 'rolling_3m', 'rolling_6m'])
        complete_fields = 0
        
        for field in ['value_native', 'yoy_pct', 'mom_pct', 'rolling_3m', 'rolling_6m']:
            if field in self.df.columns:
                completeness = 1 - (self.df[field].isna().sum() / len(self.df))
                complete_fields += completeness
        
        return complete_fields / total_fields
    
    def _calculate_overall_quality_score(self) -> float:
        """Calculate overall data quality score"""
        completeness = self._calculate_completeness_score()
        
        # Additional quality factors
        consistency_score = self._calculate_consistency_score()
        freshness_score = self._calculate_freshness_score()
        
        return (completeness * 0.5 + consistency_score * 0.3 + freshness_score * 0.2)
    
    def _calculate_consistency_score(self) -> float:
        """Calculate data consistency score"""
        if self.df.empty:
            return 0.0
        
        # Check for consistent country/series combinations
        expected_combinations = len(self.df['country'].unique()) * len(self.df['series_kind'].unique())
        actual_combinations = len(self.df.groupby(['country', 'series_kind']))
        
        return min(actual_combinations / expected_combinations, 1.0) if expected_combinations > 0 else 0.0
    
    def _calculate_freshness_score(self) -> float:
        """Calculate data freshness score"""
        if not self.latest_period:
            return 0.0
        
        days_old = (datetime.now() - self.latest_period).days
        
        if days_old <= 7:
            return 1.0
        elif days_old <= 30:
            return 0.8
        elif days_old <= 90:
            return 0.6
        else:
            return 0.4
    
    def _calculate_date_range_months(self) -> int:
        """Calculate the span of data in months"""
        if self.df.empty:
            return 0
        
        start_date = self.df['period'].min()
        end_date = self.df['period'].max()
        
        return ((end_date - start_date).days // 30) + 1
    
    def _get_country_growth(self, country: str) -> Optional[float]:
        """Get latest YoY growth for a country"""
        country_data = self.df[self.df['country'] == country]
        if country_data.empty:
            return None
        
        latest = country_data.sort_values('period').iloc[-1]
        return latest['yoy_pct'] if pd.notna(latest['yoy_pct']) else None
    
    def _get_empty_kpis(self) -> Dict[str, Any]:
        """Return empty KPI structure"""
        return {
            'uk_latest_value': None,
            'us_latest_value': None,
            'correlation': None,
            'last_updated': None,
            'total_observations': 0,
            'data_freshness_days': None,
            'quality_score': 0.0
        }
    
    def _get_empty_country_kpis(self) -> Dict[str, Any]:
        """Return empty KPI structure for a country"""
        return {
            'latest_value': None,
            'yoy_growth': None,
            'mom_growth': None,
            'trend_direction': 'no_data',
            'data_points': 0
        }

class KPIDisplayManager:
    """Manages KPI display components with modern styling"""
    
    def __init__(self, kpis: Dict[str, Any]):
        self.kpis = kpis
    
    def render_executive_summary(self):
        """Render executive summary KPI cards"""
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            self._render_growth_kpi("UK Growth", "uk_yoy_growth", "🇬🇧", "volume_index")
        
        with col2:
            self._render_growth_kpi("US Growth", "us_yoy_growth", "🇺🇸", "sales_value")
        
        with col3:
            self._render_correlation_kpi()
        
        with col4:
            self._render_data_coverage_kpi()
    
    def render_detailed_metrics(self):
        """Render detailed metrics in expandable sections"""
        
        with st.expander("📊 Detailed Performance Metrics", expanded=False):
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("🇬🇧 UK Metrics")
                self._render_country_metrics("uk")
            
            with col2:
                st.subheader("🇺🇸 US Metrics")
                self._render_country_metrics("us")
        
        with st.expander("🔗 Cross-Country Analysis", expanded=False):
            self._render_cross_country_metrics()
        
        with st.expander("📈 Data Quality & Coverage", expanded=False):
            self._render_quality_metrics()
    
    def _render_growth_kpi(self, title: str, kpi_key: str, flag: str, series_type: str):
        """Render a growth KPI card"""
        value = self.kpis.get(kpi_key)
        
        if value is not None:
            formatted_value = f"{value:.1%}"
            trend_indicator = "📈" if value > 0 else "📉" if value < 0 else "➡️"
            trend_class = "positive" if value > 0 else "negative" if value < 0 else "neutral"
        else:
            formatted_value = "N/A"
            trend_indicator = "❓"
            trend_class = "neutral"
        
        series_label = "Volume Index" if series_type == "volume_index" else "Sales Value"
        
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">{title}</div>
            <div class="kpi-value">{formatted_value}</div>
            <div class="kpi-change {trend_class}">{flag} {series_label} {trend_indicator}</div>
        </div>
        """, unsafe_allow_html=True)
    
    def _render_correlation_kpi(self):
        """Render correlation KPI card"""
        correlation = self.kpis.get('correlation')
        
        if correlation is not None:
            formatted_corr = f"{correlation:.3f}"
            strength = self.kpis.get('correlation_strength', 'unknown')
            
            if abs(correlation) >= 0.7:
                trend_class = "positive"
                strength_emoji = "🔗"
            elif abs(correlation) >= 0.4:
                trend_class = "warning" 
                strength_emoji = "🔗"
            else:
                trend_class = "negative"
                strength_emoji = "〰️"
        else:
            formatted_corr = "N/A"
            strength = "unknown"
            trend_class = "neutral"
            strength_emoji = "❓"
        
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">UK-US Correlation</div>
            <div class="kpi-value">{formatted_corr}</div>
            <div class="kpi-change {trend_class}">{strength_emoji} {strength.replace('_', ' ').title()}</div>
        </div>
        """, unsafe_allow_html=True)
    
    def _render_data_coverage_kpi(self):
        """Render data coverage KPI card"""
        total_obs = self.kpis.get('total_observations', 0)
        last_updated = self.kpis.get('last_updated')
        
        if last_updated:
            update_text = last_updated.strftime('%b %Y')
        else:
            update_text = "Unknown"
        
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Data Coverage</div>
            <div class="kpi-value">{total_obs}</div>
            <div class="kpi-change info">📅 Through {update_text}</div>
        </div>
        """, unsafe_allow_html=True)
    
    def _render_country_metrics(self, country_prefix: str):
        """Render detailed metrics for a specific country"""
        metrics = [
            (f"{country_prefix}_mom_growth", "Month-over-Month", "📆", "%"),
            (f"{country_prefix}_qoq_growth", "Quarter-over-Quarter", "📋", "%"),
            (f"{country_prefix}_mom_volatility", "MoM Volatility", "📊", "%"),
            (f"{country_prefix}_trend_strength", "Trend Strength", "📈", ""),
            (f"{country_prefix}_data_points", "Data Points", "🔢", "obs")
        ]
        
        for key, label, emoji, unit in metrics:
            value = self.kpis.get(key)
            
            if value is not None:
                if unit == "%":
                    formatted_value = f"{value:.2%}" if isinstance(value, (int, float)) else str(value)
                elif unit == "obs":
                    formatted_value = f"{value:,}"
                else:
                    formatted_value = f"{value:.3f}" if isinstance(value, (int, float)) else str(value)
            else:
                formatted_value = "N/A"
            
            st.metric(label=f"{emoji} {label}", value=formatted_value)
    
    def _render_cross_country_metrics(self):
        """Render cross-country comparative metrics"""
        col1, col2 = st.columns(2)
        
        with col1:
            # Lead-lag relationship
            lead_lag = self.kpis.get('lead_lag_relationship', {})
            relationship = lead_lag.get('relationship', 'unknown')
            
            if 'uk_leads' in relationship:
                st.metric("🔄 Lead-Lag Relationship", "UK Leads", f"{lead_lag.get('lag', 0)} months")
            elif 'us_leads' in relationship:
                st.metric("🔄 Lead-Lag Relationship", "US Leads", f"{abs(lead_lag.get('lag', 0))} months")
            else:
                st.metric("🔄 Lead-Lag Relationship", "Synchronized", "0 months")
            
            # Convergence trend
            convergence = self.kpis.get('convergence_trend', 'unknown')
            convergence_emoji = {"converging": "⬅️➡️", "diverging": "↔️", "stable": "➡️"}.get(convergence, "❓")
            st.metric("📐 Convergence Trend", f"{convergence_emoji} {convergence.title()}", "")
        
        with col2:
            # Relative performance
            rel_perf = self.kpis.get('relative_performance', {})
            leader = rel_perf.get('leader', 'unknown')
            gap = rel_perf.get('performance_gap', 0)
            
            if leader in ['UK', 'US']:
                st.metric("🏆 Performance Leader", leader, f"+{gap:.2%}" if gap else "")
            else:
                st.metric("🏆 Performance Leader", "Tied", "0.0%")
            
            # Synchronized periods
            sync_periods = self.kpis.get('synchronized_periods', 0)
            st.metric("🤝 Synchronized Periods", f"{sync_periods}", "months")
    
    def _render_quality_metrics(self):
        """Render data quality and freshness metrics"""
        col1, col2, col3 = st.columns(3)
        
        with col1:
            quality_score = self.kpis.get('quality_score', 0)
            completeness_score = self.kpis.get('completeness_score', 0)
            
            st.metric("🎯 Overall Quality", f"{quality_score:.1%}", "")
            st.metric("✅ Data Completeness", f"{completeness_score:.1%}", "")
        
        with col2:
            freshness_days = self.kpis.get('data_freshness_days', 0)
            date_range_months = self.kpis.get('date_range_months', 0)
            
            freshness_status = "🟢 Fresh" if freshness_days <= 7 else "🟡 Recent" if freshness_days <= 30 else "🔴 Stale"
            st.metric("⏰ Data Freshness", freshness_status, f"{freshness_days} days ago")
            st.metric("📊 Coverage Period", f"{date_range_months} months", "")
        
        with col3:
            countries = len(self.kpis.get('countries_available', []))
            st.metric("🌍 Countries Available", f"{countries}", "markets")
            st.metric("📈 Total Observations", f"{self.kpis.get('total_observations', 0):,}", "records")

# Export classes for easy import
__all__ = ['KPICalculator', 'KPIDisplayManager']