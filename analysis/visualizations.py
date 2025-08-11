"""
Visualization functions for retail data analysis.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Tuple, Any
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Try to import seaborn, set flag if not available
try:
    import seaborn as sns
    sns.set_palette("husl")
    HAS_SEABORN = True
except ImportError:
    HAS_SEABORN = False
    logger.warning("Seaborn not available. Some visualizations will use matplotlib only.")

# Set style for matplotlib
plt.style.use('default')


class RetailDataVisualizer:
    """
    Visualizer for retail data analysis and EDA.
    """
    
    def __init__(self, harmonized_data: pd.DataFrame, output_dir: Optional[str] = None):
        """
        Initialize visualizer with harmonized retail data.
        
        Args:
            harmonized_data: Harmonized retail data from fact_retail_harmonized
            output_dir: Directory to save plots (optional)
        """
        self.data = harmonized_data.copy()
        self.data['period'] = pd.to_datetime(self.data['period'])
        self.output_dir = Path(output_dir) if output_dir else None
        if self.output_dir:
            self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Extract time components for analysis
        self.data['year'] = self.data['period'].dt.year
        self.data['month'] = self.data['period'].dt.month
        self.data['quarter'] = self.data['period'].dt.quarter
        
        # Color mapping for countries
        self.country_colors = {'UK': '#1f77b4', 'US': '#ff7f0e'}
        
    def plot_time_series_trends(self, save_plots: bool = True) -> Dict[str, Any]:
        """
        Create time series plots for all series and countries.
        
        Args:
            save_plots: Whether to save plots to disk
            
        Returns:
            Dict with plot objects and metadata
        """
        plots = {}
        
        # Get unique series kinds
        series_kinds = self.data['series_kind'].unique()
        
        for series_kind in series_kinds:
            series_data = self.data[self.data['series_kind'] == series_kind].copy()
            
            if len(series_data) == 0:
                continue
                
            # Create subplot for each country
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=[
                    f'{series_kind.replace("_", " ").title()} - Native Values',
                    f'{series_kind.replace("_", " ").title()} - YoY Growth %',
                    f'{series_kind.replace("_", " ").title()} - MoM Growth %',
                    f'{series_kind.replace("_", " ").title()} - 12M Rolling Average'
                ],
                specs=[[{"secondary_y": False}, {"secondary_y": False}],
                       [{"secondary_y": False}, {"secondary_y": False}]]
            )
            
            for country in series_data['country'].unique():
                country_data = series_data[series_data['country'] == country].sort_values('period')
                color = self.country_colors.get(country, '#000000')
                
                # Native values
                fig.add_trace(
                    go.Scatter(
                        x=country_data['period'],
                        y=country_data['value_native'],
                        mode='lines+markers',
                        name=f'{country} - Native',
                        line=dict(color=color),
                        marker=dict(size=4)
                    ),
                    row=1, col=1
                )
                
                # YoY growth
                fig.add_trace(
                    go.Scatter(
                        x=country_data['period'],
                        y=country_data['yoy_pct'] * 100,  # Convert to percentage
                        mode='lines+markers',
                        name=f'{country} - YoY',
                        line=dict(color=color),
                        marker=dict(size=4),
                        showlegend=False
                    ),
                    row=1, col=2
                )
                
                # MoM growth
                fig.add_trace(
                    go.Scatter(
                        x=country_data['period'],
                        y=country_data['mom_pct'] * 100,  # Convert to percentage
                        mode='lines+markers',
                        name=f'{country} - MoM',
                        line=dict(color=color),
                        marker=dict(size=4),
                        showlegend=False
                    ),
                    row=2, col=1
                )
                
                # 12M rolling average
                fig.add_trace(
                    go.Scatter(
                        x=country_data['period'],
                        y=country_data['rolling_12m'],
                        mode='lines',
                        name=f'{country} - 12M Avg',
                        line=dict(color=color, width=2),
                        showlegend=False
                    ),
                    row=2, col=2
                )
            
            # Add zero lines for growth rates
            date_range = [series_data['period'].min(), series_data['period'].max()]
            fig.add_hline(y=0, row=1, col=2, line_dash="dash", line_color="gray", opacity=0.5)
            fig.add_hline(y=0, row=2, col=1, line_dash="dash", line_color="gray", opacity=0.5)
            
            # Update layout
            fig.update_layout(
                height=800,
                title_text=f"{series_kind.replace('_', ' ').title()} - Comprehensive View",
                showlegend=True
            )
            
            # Update y-axis labels
            fig.update_yaxes(title_text="Value", row=1, col=1)
            fig.update_yaxes(title_text="YoY Growth (%)", row=1, col=2)
            fig.update_yaxes(title_text="MoM Growth (%)", row=2, col=1)
            fig.update_yaxes(title_text="12M Rolling Avg", row=2, col=2)
            
            plots[f'{series_kind}_trends'] = fig
            
            if save_plots and self.output_dir:
                fig.write_html(self.output_dir / f'{series_kind}_trends.html')
                logger.info(f"Saved {series_kind} trends plot")
        
        return plots
    
    def plot_seasonal_patterns(self, save_plots: bool = True) -> Dict[str, Any]:
        """
        Create seasonal pattern visualizations.
        
        Args:
            save_plots: Whether to save plots to disk
            
        Returns:
            Dict with plot objects
        """
        plots = {}
        
        # Monthly seasonal patterns
        for series_kind in self.data['series_kind'].unique():
            series_data = self.data[self.data['series_kind'] == series_kind].copy()
            
            if len(series_data) == 0:
                continue
            
            # Calculate monthly averages
            monthly_avg = series_data.groupby(['country', 'month'])['value_native'].mean().reset_index()
            
            fig = px.line(
                monthly_avg,
                x='month',
                y='value_native',
                color='country',
                title=f'Seasonal Pattern - {series_kind.replace("_", " ").title()}',
                labels={'value_native': 'Average Value', 'month': 'Month'},
                color_discrete_map=self.country_colors
            )
            
            fig.update_layout(
                xaxis=dict(tickmode='linear', dtick=1),
                height=500
            )
            
            plots[f'{series_kind}_seasonal'] = fig
            
            if save_plots and self.output_dir:
                fig.write_html(self.output_dir / f'{series_kind}_seasonal.html')
                logger.info(f"Saved {series_kind} seasonal plot")
        
        # Combined seasonal heatmap
        fig, axes = plt.subplots(len(self.data['series_kind'].unique()), 2, figsize=(15, 8))
        if len(self.data['series_kind'].unique()) == 1:
            axes = axes.reshape(1, -1)
        
        for i, series_kind in enumerate(self.data['series_kind'].unique()):
            for j, country in enumerate(['UK', 'US']):
                subset = self.data[
                    (self.data['series_kind'] == series_kind) & 
                    (self.data['country'] == country)
                ].copy()
                
                if len(subset) > 0:
                    # Create month-year pivot for heatmap
                    subset['year'] = subset['period'].dt.year
                    subset['month'] = subset['period'].dt.month
                    
                    pivot_data = subset.pivot_table(
                        values='value_native',
                        index='month',
                        columns='year',
                        aggfunc='mean'
                    )
                    
                    if HAS_SEABORN:
                        sns.heatmap(
                            pivot_data,
                            ax=axes[i, j],
                            cmap='YlOrRd',
                            cbar=True,
                            fmt='.1f'
                        )
                    else:
                        # Fallback to matplotlib imshow
                        im = axes[i, j].imshow(pivot_data, cmap='YlOrRd', aspect='auto')
                        axes[i, j].set_xticks(range(len(pivot_data.columns)))
                        axes[i, j].set_xticklabels(pivot_data.columns)
                        axes[i, j].set_yticks(range(len(pivot_data.index)))
                        axes[i, j].set_yticklabels(pivot_data.index)
                        plt.colorbar(im, ax=axes[i, j])
                    axes[i, j].set_title(f'{country} - {series_kind.replace("_", " ").title()}')
                    axes[i, j].set_xlabel('Year')
                    axes[i, j].set_ylabel('Month')
        
        plt.tight_layout()
        plots['seasonal_heatmap'] = fig
        
        if save_plots and self.output_dir:
            plt.savefig(self.output_dir / 'seasonal_heatmap.png', dpi=300, bbox_inches='tight')
            logger.info("Saved seasonal heatmap")
        
        plt.close()
        
        return plots
    
    def plot_correlation_matrix(self, save_plots: bool = True) -> Dict[str, Any]:
        """
        Create correlation matrix visualizations.
        
        Args:
            save_plots: Whether to save plots to disk
            
        Returns:
            Dict with plot objects
        """
        plots = {}
        
        # Prepare correlation data
        uk_data = self.data[self.data['country'] == 'UK'].set_index('period')
        us_data = self.data[self.data['country'] == 'US'].set_index('period')
        
        # Find common periods
        common_periods = uk_data.index.intersection(us_data.index)
        
        if len(common_periods) > 0:
            uk_common = uk_data.loc[common_periods]
            us_common = us_data.loc[common_periods]
            
            # Create correlation matrix
            metrics = ['value_native', 'mom_pct', 'yoy_pct']
            
            for metric in metrics:
                if uk_common[metric].notna().any() and us_common[metric].notna().any():
                    # Create scatter plot with trend line
                    fig = px.scatter(
                        x=uk_common[metric],
                        y=us_common[metric],
                        title=f'UK vs US Correlation - {metric.replace("_", " ").title()}',
                        labels={
                            'x': f'UK {metric.replace("_", " ").title()}',
                            'y': f'US {metric.replace("_", " ").title()}'
                        },
                        trendline='ols'
                    )
                    
                    # Add correlation coefficient
                    corr_coef = uk_common[metric].corr(us_common[metric])
                    fig.add_annotation(
                        x=0.05, y=0.95,
                        xref="paper", yref="paper",
                        text=f"Correlation: {corr_coef:.3f}",
                        showarrow=False,
                        bgcolor="white",
                        bordercolor="black",
                        borderwidth=1
                    )
                    
                    fig.update_layout(height=500)
                    plots[f'correlation_{metric}'] = fig
                    
                    if save_plots and self.output_dir:
                        fig.write_html(self.output_dir / f'correlation_{metric}.html')
                        logger.info(f"Saved correlation plot for {metric}")
        
        return plots
    
    def plot_distribution_analysis(self, save_plots: bool = True) -> Dict[str, Any]:
        """
        Create distribution analysis plots.
        
        Args:
            save_plots: Whether to save plots to disk
            
        Returns:
            Dict with plot objects
        """
        plots = {}
        
        # Growth rate distributions
        metrics = ['mom_pct', 'yoy_pct']
        
        for metric in metrics:
            fig, axes = plt.subplots(1, 2, figsize=(15, 6))
            
            for i, country in enumerate(['UK', 'US']):
                country_data = self.data[self.data['country'] == country]
                
                if not country_data[metric].isna().all():
                    if HAS_SEABORN:
                        # Histogram with KDE using seaborn
                        sns.histplot(
                            data=country_data,
                            x=metric,
                            hue='series_kind',
                            kde=True,
                            ax=axes[i],
                            alpha=0.7
                        )
                    else:
                        # Fallback to matplotlib histogram
                        for series in country_data['series_kind'].unique():
                            series_data = country_data[country_data['series_kind'] == series][metric].dropna()
                            axes[i].hist(series_data, alpha=0.7, label=series, bins=20)
                        axes[i].legend()
                    
                    axes[i].set_title(f'{country} - {metric.replace("_", " ").title()} Distribution')
                    axes[i].axvline(0, color='red', linestyle='--', alpha=0.5)
            
            plt.tight_layout()
            plots[f'distribution_{metric}'] = fig
            
            if save_plots and self.output_dir:
                plt.savefig(self.output_dir / f'distribution_{metric}.png', dpi=300, bbox_inches='tight')
                logger.info(f"Saved distribution plot for {metric}")
            
            plt.close()
        
        return plots
    
    def plot_outlier_analysis(self, outliers_dict: Dict[str, Any], save_plots: bool = True) -> Dict[str, Any]:
        """
        Create outlier analysis visualizations.
        
        Args:
            outliers_dict: Dictionary with outlier data from descriptive_stats
            save_plots: Whether to save plots to disk
            
        Returns:
            Dict with plot objects
        """
        plots = {}
        
        # Box plots for outlier detection
        metrics = ['value_native', 'mom_pct', 'yoy_pct']
        
        for metric in metrics:
            fig = make_subplots(
                rows=1, cols=len(self.data['series_kind'].unique()),
                subplot_titles=[s.replace('_', ' ').title() for s in self.data['series_kind'].unique()]
            )
            
            for i, series_kind in enumerate(self.data['series_kind'].unique()):
                series_data = self.data[self.data['series_kind'] == series_kind]
                
                for country in ['UK', 'US']:
                    country_data = series_data[series_data['country'] == country]
                    
                    if not country_data[metric].isna().all():
                        fig.add_trace(
                            go.Box(
                                y=country_data[metric],
                                name=country,
                                boxpoints='outliers',
                                marker_color=self.country_colors.get(country)
                            ),
                            row=1, col=i+1
                        )
            
            fig.update_layout(
                title=f'Outlier Analysis - {metric.replace("_", " ").title()}',
                height=500,
                showlegend=True
            )
            
            plots[f'outliers_{metric}'] = fig
            
            if save_plots and self.output_dir:
                fig.write_html(self.output_dir / f'outliers_{metric}.html')
                logger.info(f"Saved outlier plot for {metric}")
        
        return plots
    
    def create_dashboard_summary(self, save_plots: bool = True) -> go.Figure:
        """
        Create a comprehensive dashboard summary plot.
        
        Args:
            save_plots: Whether to save plots to disk
            
        Returns:
            Plotly figure with dashboard summary
        """
        # Create 2x2 subplot layout
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=[
                'Latest Values Comparison',
                'YoY Growth Trends (Last 12 Months)',
                'Volatility Analysis (MoM Std Dev)',
                'Data Coverage Timeline'
            ],
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # 1. Latest values comparison
        latest_data = self.data.loc[self.data.groupby(['country', 'series_kind'])['period'].idxmax()]
        
        for country in latest_data['country'].unique():
            country_latest = latest_data[latest_data['country'] == country]
            fig.add_trace(
                go.Bar(
                    x=country_latest['series_kind'],
                    y=country_latest['value_native'],
                    name=f'{country} Latest',
                    marker_color=self.country_colors.get(country)
                ),
                row=1, col=1
            )
        
        # 2. YoY growth trends (last 12 months)
        recent_data = self.data[
            self.data['period'] >= self.data['period'].max() - pd.DateOffset(months=11)
        ].copy()
        
        for country in recent_data['country'].unique():
            for series in recent_data['series_kind'].unique():
                subset = recent_data[
                    (recent_data['country'] == country) & 
                    (recent_data['series_kind'] == series)
                ].sort_values('period')
                
                if len(subset) > 0:
                    fig.add_trace(
                        go.Scatter(
                            x=subset['period'],
                            y=subset['yoy_pct'] * 100,
                            mode='lines+markers',
                            name=f'{country} {series}',
                            line=dict(color=self.country_colors.get(country)),
                            showlegend=False
                        ),
                        row=1, col=2
                    )
        
        # 3. Volatility analysis
        volatility = self.data.groupby(['country', 'series_kind'])['mom_pct'].std().reset_index()
        volatility['mom_pct'] = volatility['mom_pct'] * 100  # Convert to percentage
        
        for country in volatility['country'].unique():
            country_vol = volatility[volatility['country'] == country]
            fig.add_trace(
                go.Bar(
                    x=country_vol['series_kind'],
                    y=country_vol['mom_pct'],
                    name=f'{country} Volatility',
                    marker_color=self.country_colors.get(country),
                    showlegend=False
                ),
                row=2, col=1
            )
        
        # 4. Data coverage timeline
        coverage = self.data.groupby(['country', 'series_kind']).agg({
            'period': ['min', 'max', 'count']
        }).reset_index()
        coverage.columns = ['country', 'series_kind', 'start_date', 'end_date', 'count']
        
        for i, (_, row) in enumerate(coverage.iterrows()):
            fig.add_trace(
                go.Scatter(
                    x=[row['start_date'], row['end_date']],
                    y=[f"{row['country']} {row['series_kind']}", f"{row['country']} {row['series_kind']}"],
                    mode='lines+markers',
                    name=f"{row['country']} {row['series_kind']}",
                    line=dict(color=self.country_colors.get(row['country']), width=8),
                    showlegend=False
                ),
                row=2, col=2
            )
        
        # Update layout
        fig.update_layout(
            height=800,
            title_text="Retail Data Analysis Dashboard",
            showlegend=True
        )
        
        # Update axis labels
        fig.update_yaxes(title_text="Value", row=1, col=1)
        fig.update_yaxes(title_text="YoY Growth (%)", row=1, col=2)
        fig.update_yaxes(title_text="MoM Volatility (%)", row=2, col=1)
        fig.update_yaxes(title_text="Series", row=2, col=2)
        
        if save_plots and self.output_dir:
            fig.write_html(self.output_dir / 'dashboard_summary.html')
            logger.info("Saved dashboard summary")
        
        return fig


def create_all_visualizations(data_path: str, output_dir: str) -> Dict[str, Any]:
    """
    Create all visualizations for retail data analysis.
    
    Args:
        data_path: Path to harmonized parquet file
        output_dir: Directory to save plots
        
    Returns:
        Dict with all plot objects and metadata
    """
    logger.info(f"Loading data from {data_path}")
    data = pd.read_parquet(data_path)
    
    visualizer = RetailDataVisualizer(data, output_dir)
    
    # Create all visualizations
    all_plots = {}
    
    all_plots.update(visualizer.plot_time_series_trends())
    all_plots.update(visualizer.plot_seasonal_patterns())
    all_plots.update(visualizer.plot_correlation_matrix())
    all_plots.update(visualizer.plot_distribution_analysis())
    
    # Create dashboard summary
    all_plots['dashboard_summary'] = visualizer.create_dashboard_summary()
    
    logger.info(f"Created {len(all_plots)} visualizations in {output_dir}")
    
    return all_plots