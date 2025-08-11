"""
Chart Components for UK vs US Retail Intelligence Dashboard
===========================================================

This module contains specialized chart components following modern data visualization
best practices and consistent styling.
"""

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import streamlit as st

# Modern color palette with enhanced contrast for readability
COLOR_PALETTE = {
    'uk': '#1e40af',           # Darker professional blue for better contrast
    'us': '#ea580c',           # Darker complementary orange
    'positive': '#047857',      # Darker success green
    'negative': '#b91c1c',      # Darker alert red
    'neutral': '#4b5563',       # Darker neutral gray
    'background': '#ffffff',    # Clean white
    'grid': 'rgba(156,163,175,0.3)',  # More visible grid
    'text': '#111827'          # Very dark text for maximum readability
}

# Chart styling constants
CHART_FONT = dict(family="Inter, -apple-system, BlinkMacSystemFont, sans-serif", size=12)
CHART_HEIGHT = 500
CHART_MARGIN = dict(l=60, r=60, t=60, b=60)

def apply_modern_layout(fig: go.Figure, title: str = "", height: int = CHART_HEIGHT) -> go.Figure:
    """Apply modern styling to a Plotly figure with enhanced readability"""
    
    fig.update_layout(
        title=dict(
            text=f"<b>{title}</b>" if title else "",
            font=dict(size=18, family=CHART_FONT['family'], color='#1a1a1a'),
            x=0.02,
            y=0.95,
            xanchor='left'
        ),
        height=height,
        plot_bgcolor=COLOR_PALETTE['background'],
        paper_bgcolor=COLOR_PALETTE['background'],
        font=dict(
            family=CHART_FONT['family'],
            size=13,
            color='#2d2d2d'
        ),
        margin=CHART_MARGIN,
        hovermode='x unified',
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(255,255,255,0.95)",
            bordercolor="rgba(0,0,0,0.2)",
            borderwidth=1,
            font=dict(size=12, color='#2d2d2d')
        )
    )
    
    # Update axes styling with better contrast
    fig.update_xaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='rgba(200,200,200,0.4)',
        showline=True,
        linewidth=1.5,
        linecolor='rgba(100,100,100,0.6)',
        tickfont=dict(size=12, color='#2d2d2d'),
        title_font=dict(size=14, color='#1a1a1a', family=CHART_FONT['family']),
        tickcolor='#666666',
        ticklen=5
    )
    
    fig.update_yaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='rgba(200,200,200,0.4)',
        showline=True,
        linewidth=1.5,
        linecolor='rgba(100,100,100,0.6)',
        tickfont=dict(size=12, color='#2d2d2d'),
        title_font=dict(size=14, color='#1a1a1a', family=CHART_FONT['family']),
        tickcolor='#666666',
        ticklen=5
    )
    
    return fig

class TrendChartBuilder:
    """Builder class for creating sophisticated trend charts"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.fig = None
        
    def create_multi_series_trend(self, 
                                countries: List[str], 
                                value_column: str = 'value_native',
                                show_secondary_axis: bool = True) -> go.Figure:
        """Create a multi-series trend chart with dual y-axes if needed"""
        
        # Determine if we need secondary axis
        use_secondary = (len(countries) > 1 and 
                        show_secondary_axis and 
                        value_column == 'value_native' and
                        self._has_different_units(countries))
        
        if use_secondary:
            self.fig = make_subplots(specs=[[{"secondary_y": True}]])
        else:
            self.fig = go.Figure()
        
        for i, country in enumerate(countries):
            country_data = self.df[self.df['country'] == country].sort_values('period')
            
            if country_data.empty:
                continue
                
            # Determine y-axis assignment
            use_secondary_y = use_secondary and (country == 'US')
            
            # Get series metadata
            series_kind = country_data['series_kind'].iloc[0] if not country_data.empty else 'Unknown'
            unit = country_data['unit'].iloc[0] if not country_data.empty else ''
            
            # Create trace
            trace = go.Scatter(
                x=country_data['period'],
                y=country_data[value_column],
                mode='lines+markers',
                name=f"{country} ({series_kind})",
                line=dict(
                    color=COLOR_PALETTE[country.lower()],
                    width=3,
                    shape='spline',
                    smoothing=0.3
                ),
                marker=dict(
                    size=8,
                    symbol='circle',
                    line=dict(width=2, color='white')
                ),
                hovertemplate=f"""
                <b style='color: #111827; font-size: 14px;'>{country}</b><br>
                <b style='color: #374151; font-size: 12px;'>%{{fullData.name}}</b><br>
                <span style='color: #4b5563;'>Date: %{{x}}</span><br>
                <span style='color: #1f2937; font-weight: 600;'>Value: %{{y:,.1f}} {unit}</span><br>
                <extra></extra>
                """
            )
            
            if use_secondary:
                self.fig.add_trace(trace, secondary_y=use_secondary_y)
            else:
                self.fig.add_trace(trace)
        
        # Update layout and axes
        self._configure_trend_axes(countries, use_secondary, value_column)
        apply_modern_layout(self.fig, "Retail Trends Over Time")
        
        return self.fig
    
    def add_trend_annotations(self, annotations: List[Dict]) -> 'TrendChartBuilder':
        """Add contextual annotations to the trend chart"""
        if not self.fig:
            return self
            
        for ann in annotations:
            self.fig.add_annotation(
                x=ann['x'],
                y=ann['y'],
                text=ann['text'],
                showarrow=True,
                arrowhead=2,
                arrowsize=1,
                arrowwidth=2,
                arrowcolor=ann.get('color', COLOR_PALETTE['neutral']),
                bgcolor="rgba(255,255,255,0.9)",
                bordercolor=ann.get('color', COLOR_PALETTE['neutral']),
                borderwidth=1,
                font=dict(size=10)
            )
        
        return self
    
    def add_trend_lines(self, show_trend: bool = True) -> 'TrendChartBuilder':
        """Add trend lines to the chart"""
        if not self.fig or not show_trend:
            return self
            
        # Add polynomial trend lines for each series
        for trace in self.fig.data:
            if hasattr(trace, 'y') and len(trace.y) > 3:
                # Calculate trend
                x_numeric = pd.to_datetime(trace.x).map(pd.Timestamp.timestamp)
                z = np.polyfit(x_numeric, trace.y, 1)
                p = np.poly1d(z)
                
                self.fig.add_trace(go.Scatter(
                    x=trace.x,
                    y=p(x_numeric),
                    mode='lines',
                    name=f"{trace.name} Trend",
                    line=dict(
                        dash='dash',
                        width=2,
                        color=trace.line.color
                    ),
                    opacity=0.7,
                    showlegend=False,
                    hoverinfo='skip'
                ))
        
        return self
    
    def _has_different_units(self, countries: List[str]) -> bool:
        """Check if countries have different measurement units"""
        units = []
        for country in countries:
            country_data = self.df[self.df['country'] == country]
            if not country_data.empty:
                units.append(country_data['unit'].iloc[0])
        return len(set(units)) > 1
    
    def _configure_trend_axes(self, countries: List[str], use_secondary: bool, value_column: str):
        """Configure axes for trend chart"""
        if not self.fig:
            return
            
        # Primary y-axis
        primary_country = countries[0] if countries else "Primary"
        primary_data = self.df[self.df['country'] == primary_country]
        primary_unit = primary_data['unit'].iloc[0] if not primary_data.empty else ""
        primary_series = primary_data['series_kind'].iloc[0] if not primary_data.empty else ""
        
        if use_secondary:
            # Configure primary y-axis with proper range
            primary_values = primary_data[value_column].dropna()
            if not primary_values.empty:
                y_min = primary_values.min() * 0.95  # Add 5% padding below
                y_max = primary_values.max() * 1.05  # Add 5% padding above
                
                self.fig.update_yaxes(
                    title_text=f"{primary_country} {primary_series} ({primary_unit})",
                    range=[y_min, y_max],
                    secondary_y=False
                )
            
            # Secondary y-axis
            if len(countries) > 1:
                secondary_country = countries[1]
                secondary_data = self.df[self.df['country'] == secondary_country]
                secondary_unit = secondary_data['unit'].iloc[0] if not secondary_data.empty else ""
                secondary_series = secondary_data['series_kind'].iloc[0] if not secondary_data.empty else ""
                
                # Configure secondary y-axis with proper range
                secondary_values = secondary_data[value_column].dropna()
                if not secondary_values.empty:
                    y2_min = secondary_values.min() * 0.95
                    y2_max = secondary_values.max() * 1.05
                    
                    self.fig.update_yaxes(
                        title_text=f"{secondary_country} {secondary_series} ({secondary_unit})",
                        range=[y2_min, y2_max],
                        showgrid=False,
                        secondary_y=True
                    )
        else:
            y_title = "Value"
            if len(countries) == 1:
                y_title = f"{primary_series}"
            elif value_column == 'value_rebased':
                y_title = "Rebased Index (2019=100)"
                
            self.fig.update_yaxes(title_text=y_title)
        
        self.fig.update_xaxes(title_text="Period")

class CorrelationChartBuilder:
    """Builder for correlation analysis charts"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
        
    def create_scatter_correlation(self, include_timeline: bool = True) -> go.Figure:
        """Create correlation scatter plot with timeline coloring"""
        
        # Prepare correlation data
        uk_data = self.df[self.df['country'] == 'UK'][['period', 'value_native']].rename(
            columns={'value_native': 'uk_value'}
        )
        us_data = self.df[self.df['country'] == 'US'][['period', 'value_native']].rename(
            columns={'value_native': 'us_value'}
        )
        
        merged = pd.merge(uk_data, us_data, on='period', how='inner')
        
        if len(merged) < 3:
            return self._create_no_data_figure("Insufficient data for correlation analysis")
        
        fig = go.Figure()
        
        # Create scatter plot
        scatter_trace = go.Scatter(
            x=merged['uk_value'],
            y=merged['us_value'],
            mode='markers',
            name='UK vs US Values',
            marker=dict(
                size=12,
                color=merged.index if include_timeline else COLOR_PALETTE['uk'],
                colorscale='Viridis' if include_timeline else None,
                showscale=include_timeline,
                colorbar=dict(title="Time Sequence", x=1.02) if include_timeline else None,
                line=dict(width=2, color='white'),
                opacity=0.8
            ),
            text=merged['period'].dt.strftime('%Y-%m'),
            hovertemplate="""
            <b style='color: #111827; font-size: 14px;'>%{text}</b><br>
            <span style='color: #1e40af; font-weight: 600;'>UK Value: %{x:,.1f}</span><br>
            <span style='color: #ea580c; font-weight: 600;'>US Value: %{y:,.1f}</span><br>
            <extra></extra>
            """
        )
        
        fig.add_trace(scatter_trace)
        
        # Add correlation trend line
        correlation_coef = merged[['uk_value', 'us_value']].corr().iloc[0, 1]
        if abs(correlation_coef) > 0.1:  # Only show trend line if meaningful correlation
            z = np.polyfit(merged['uk_value'], merged['us_value'], 1)
            p = np.poly1d(z)
            
            fig.add_trace(go.Scatter(
                x=merged['uk_value'],
                y=p(merged['uk_value']),
                mode='lines',
                name=f'Trend (r={correlation_coef:.3f})',
                line=dict(
                    dash='dash',
                    color=COLOR_PALETTE['positive'] if correlation_coef > 0 else COLOR_PALETTE['negative'],
                    width=3
                ),
                hoverinfo='skip'
            ))
        
        # Update layout
        apply_modern_layout(fig, "UK-US Retail Value Correlation", 450)
        
        fig.update_layout(
            xaxis_title="UK Volume Index",
            yaxis_title="US Sales Value (USD Millions)"
        )
        
        return fig
    
    def create_rolling_correlation(self, window: int = 6) -> go.Figure:
        """Create rolling correlation chart"""
        
        # Prepare data
        uk_data = self.df[self.df['country'] == 'UK'][['period', 'value_native']].sort_values('period')
        us_data = self.df[self.df['country'] == 'US'][['period', 'value_native']].sort_values('period')
        
        merged = pd.merge(uk_data, us_data, on='period', how='inner', suffixes=('_uk', '_us'))
        
        if len(merged) < window + 2:
            return self._create_no_data_figure("Insufficient data for rolling correlation")
        
        # Calculate rolling correlation
        merged['rolling_corr'] = merged['value_native_uk'].rolling(window=window).corr(
            merged['value_native_us']
        )
        
        # Remove NaN values
        merged = merged.dropna(subset=['rolling_corr'])
        
        fig = go.Figure()
        
        # Add correlation line
        fig.add_trace(go.Scatter(
            x=merged['period'],
            y=merged['rolling_corr'],
            mode='lines+markers',
            name=f'{window}-Month Rolling Correlation',
            line=dict(color=COLOR_PALETTE['uk'], width=3),
            marker=dict(size=6),
            hovertemplate="""
            <b style='color: #111827; font-size: 14px;'>Rolling Correlation</b><br>
            <span style='color: #4b5563;'>Period: %{x}</span><br>
            <span style='color: #1f2937; font-weight: 600;'>Correlation: %{y:.3f}</span><br>
            <extra></extra>
            """
        ))
        
        # Add reference lines
        fig.add_hline(y=0.7, line_dash="dot", line_color=COLOR_PALETTE['positive'], 
                     annotation_text="Strong Correlation", opacity=0.7)
        fig.add_hline(y=0.3, line_dash="dot", line_color=COLOR_PALETTE['neutral'],
                     annotation_text="Moderate Correlation", opacity=0.7)
        fig.add_hline(y=0, line_dash="solid", line_color=COLOR_PALETTE['text'],
                     opacity=0.5)
        
        apply_modern_layout(fig, f"{window}-Month Rolling Correlation", 400)
        fig.update_layout(
            xaxis_title="Period",
            yaxis_title="Correlation Coefficient",
            yaxis=dict(range=[-1, 1])
        )
        
        return fig
    
    def _create_no_data_figure(self, message: str) -> go.Figure:
        """Create a figure displaying a no-data message"""
        fig = go.Figure()
        fig.add_annotation(
            text=message,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            xanchor='center', yanchor='middle',
            showarrow=False,
            font=dict(size=16, color=COLOR_PALETTE['neutral'])
        )
        apply_modern_layout(fig, height=400)
        return fig

class GrowthChartBuilder:
    """Builder for growth analysis charts"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
        
    def create_growth_comparison(self, growth_type: str = 'yoy_pct') -> go.Figure:
        """Create growth rate comparison chart"""
        
        # Prepare growth data
        growth_data = []
        for country in ['UK', 'US']:
            country_df = self.df[self.df['country'] == country].sort_values('period')
            for _, row in country_df.iterrows():
                if pd.notna(row[growth_type]):
                    growth_data.append({
                        'period': row['period'],
                        'country': country,
                        'growth': row[growth_type] * 100,  # Convert to percentage
                        'series_type': row['series_kind']
                    })
        
        if not growth_data:
            return self._create_no_data_figure("No growth data available")
        
        growth_df = pd.DataFrame(growth_data)
        
        fig = go.Figure()
        
        # Add bars for each country
        for country in growth_df['country'].unique():
            country_data = growth_df[growth_df['country'] == country]
            
            fig.add_trace(go.Bar(
                x=country_data['period'],
                y=country_data['growth'],
                name=f"{country} Growth Rate",
                marker_color=COLOR_PALETTE[country.lower()],
                opacity=0.8,
                hovertemplate=f"""
                <b style='color: #111827; font-size: 14px;'>{country}</b><br>
                <span style='color: #4b5563;'>Period: %{{x}}</span><br>
                <span style='color: #1f2937; font-weight: 600;'>Growth: %{{y:.1f}}%</span><br>
                <extra></extra>
                """
            ))
        
        # Add zero reference line
        fig.add_hline(y=0, line_dash="dash", line_color=COLOR_PALETTE['text'], opacity=0.5)
        
        # Add average growth lines
        for country in growth_df['country'].unique():
            country_data = growth_df[growth_df['country'] == country]
            avg_growth = country_data['growth'].mean()
            
            fig.add_hline(
                y=avg_growth,
                line_dash="dot",
                line_color=COLOR_PALETTE[country.lower()],
                annotation_text=f"{country} Avg: {avg_growth:.1f}%",
                annotation_position="top left" if country == 'UK' else "top right",
                opacity=0.7
            )
        
        growth_title = "Year-over-Year Growth" if growth_type == 'yoy_pct' else "Month-over-Month Growth"
        apply_modern_layout(fig, f"{growth_title} Comparison", 450)
        
        fig.update_layout(
            xaxis_title="Period",
            yaxis_title="Growth Rate (%)",
            barmode='group'
        )
        
        return fig
    
    def create_volatility_analysis(self) -> go.Figure:
        """Create growth volatility comparison"""
        
        volatility_data = []
        
        for country in ['UK', 'US']:
            country_df = self.df[self.df['country'] == country].sort_values('period')
            
            if len(country_df) > 3:
                # Calculate rolling volatility (standard deviation of growth rates)
                country_df['mom_volatility'] = country_df['mom_pct'].rolling(window=3).std() * 100
                country_df['yoy_volatility'] = country_df['yoy_pct'].rolling(window=3).std() * 100
                
                for _, row in country_df.iterrows():
                    if pd.notna(row['mom_volatility']):
                        volatility_data.append({
                            'period': row['period'],
                            'country': country,
                            'mom_volatility': row['mom_volatility'],
                            'yoy_volatility': row['yoy_volatility']
                        })
        
        if not volatility_data:
            return self._create_no_data_figure("Insufficient data for volatility analysis")
        
        vol_df = pd.DataFrame(volatility_data)
        
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=("Month-over-Month Volatility", "Year-over-Year Volatility"),
            vertical_spacing=0.1
        )
        
        # MoM volatility
        for country in vol_df['country'].unique():
            country_data = vol_df[vol_df['country'] == country]
            
            fig.add_trace(
                go.Scatter(
                    x=country_data['period'],
                    y=country_data['mom_volatility'],
                    mode='lines+markers',
                    name=f"{country} MoM Volatility",
                    line=dict(color=COLOR_PALETTE[country.lower()], width=2),
                    marker=dict(size=6)
                ),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Scatter(
                    x=country_data['period'],
                    y=country_data['yoy_volatility'],
                    mode='lines+markers',
                    name=f"{country} YoY Volatility",
                    line=dict(color=COLOR_PALETTE[country.lower()], width=2),
                    marker=dict(size=6),
                    showlegend=False
                ),
                row=2, col=1
            )
        
        fig.update_layout(height=600)
        apply_modern_layout(fig, "Growth Volatility Analysis", 600)
        
        return fig
    
    def _create_no_data_figure(self, message: str) -> go.Figure:
        """Create a figure displaying a no-data message"""
        fig = go.Figure()
        fig.add_annotation(
            text=message,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            xanchor='center', yanchor='middle',
            showarrow=False,
            font=dict(size=16, color=COLOR_PALETTE['neutral'])
        )
        apply_modern_layout(fig, height=400)
        return fig

# Export builders for easy import
__all__ = ['TrendChartBuilder', 'CorrelationChartBuilder', 'GrowthChartBuilder', 'COLOR_PALETTE']