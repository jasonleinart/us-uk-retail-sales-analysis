#!/usr/bin/env python3
"""
Run comprehensive correlation analysis between UK and US retail patterns.
"""

import sys
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import json

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from analysis.correlation_analysis import comprehensive_correlation_analysis, RetailCorrelationAnalyzer


def setup_logging():
    """Setup logging configuration."""
    log_dir = project_root / 'logs'
    log_dir.mkdir(exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_dir / 'correlation_analysis.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


def create_correlation_visualizations(results: dict, output_dir: Path) -> Dict[str, Any]:
    """Create comprehensive correlation visualizations."""
    
    viz_dir = output_dir / 'visualizations'
    viz_dir.mkdir(exist_ok=True)
    
    # Get logger
    logger = logging.getLogger(__name__)
    
    visualizations = {}
    
    # 1. Basic Correlation Heatmap
    basic_corr = results['basic_correlations']
    if basic_corr['pearson']:
        fig = create_correlation_heatmap(basic_corr)
        fig.write_html(viz_dir / 'correlation_heatmap.html')
        visualizations['correlation_heatmap'] = fig
        logger.info("Created correlation heatmap")
    
    # 2. Cross-Correlation Function Plot
    temporal_corr = results['temporal_correlations']
    if temporal_corr['cross_correlations']:
        fig = create_cross_correlation_plot(temporal_corr)
        fig.write_html(viz_dir / 'cross_correlation_plot.html')
        visualizations['cross_correlation'] = fig
        logger.info("Created cross-correlation plot")
    
    # 3. Rolling Correlations Time Series
    rolling_corr = results['rolling_correlations']
    if rolling_corr['time_series']:
        fig = create_rolling_correlation_plot(rolling_corr)
        fig.write_html(viz_dir / 'rolling_correlations.html')
        visualizations['rolling_correlations'] = fig
        logger.info("Created rolling correlations plot")
    
    # 4. Lead-Lag Analysis Visualization
    if temporal_corr['lead_lag_analysis']:
        fig = create_lead_lag_analysis_plot(temporal_corr)
        fig.write_html(viz_dir / 'lead_lag_analysis.html')
        visualizations['lead_lag_analysis'] = fig
        logger.info("Created lead-lag analysis plot")
    
    # 5. Comparative Dashboard
    fig = create_correlation_dashboard(results)
    fig.write_html(viz_dir / 'correlation_dashboard.html')
    visualizations['dashboard'] = fig
    logger.info("Created correlation dashboard")
    
    return visualizations


def create_correlation_heatmap(basic_corr: dict) -> go.Figure:
    """Create correlation heatmap visualization."""
    
    # Extract correlation data for heatmap
    correlations_data = []
    comparisons = []
    metrics = []
    
    for comparison, metric_corrs in basic_corr['pearson'].items():
        for metric, corr_data in metric_corrs.items():
            correlations_data.append(corr_data['correlation'])
            comparisons.append(comparison.replace('_', ' '))
            metrics.append(metric.replace('_', ' ').title())
    
    if not correlations_data:
        # Create empty plot if no data
        fig = go.Figure()
        fig.add_annotation(text="No correlation data available", 
                          xref="paper", yref="paper", x=0.5, y=0.5)
        fig.update_layout(title="Correlation Heatmap - No Data Available")
        return fig
    
    # Create DataFrame for heatmap
    df = pd.DataFrame({
        'Comparison': comparisons,
        'Metric': metrics,
        'Correlation': correlations_data
    })
    
    # Pivot for heatmap
    heatmap_data = df.pivot(index='Comparison', columns='Metric', values='Correlation')
    
    fig = go.Figure(data=go.Heatmap(
        z=heatmap_data.values,
        x=heatmap_data.columns,
        y=heatmap_data.index,
        colorscale='RdBu',
        zmid=0,
        text=np.around(heatmap_data.values, 3),
        texttemplate="%{text}",
        textfont={"size": 10},
        hoverongaps=False
    ))
    
    fig.update_layout(
        title="UK vs US Retail Patterns - Correlation Heatmap",
        xaxis_title="Metrics",
        yaxis_title="Country Comparisons",
        height=600
    )
    
    return fig


def create_cross_correlation_plot(temporal_corr: dict) -> go.Figure:
    """Create cross-correlation function plots."""
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=["Native Values", "MoM Growth", "YoY Growth", "Summary"],
        specs=[[{"secondary_y": False}, {"secondary_y": False}],
               [{"secondary_y": False}, {"secondary_y": False}]]
    )
    
    colors = px.colors.qualitative.Set1
    
    plot_created = False
    for i, (comparison, metrics) in enumerate(temporal_corr['cross_correlations'].items()):
        color = colors[i % len(colors)]
        
        for j, (metric, ccf_data) in enumerate(metrics.items()):
            if metric in ['value_native', 'mom_pct', 'yoy_pct']:
                row = 1 if metric in ['value_native', 'mom_pct'] else 2
                col = 1 if metric in ['value_native', 'yoy_pct'] else 2
                
                if row <= 2 and col <= 2:  # Only plot first few
                    fig.add_trace(
                        go.Scatter(
                            x=ccf_data['lags'],
                            y=ccf_data['correlations'],
                            mode='lines+markers',
                            name=f"{comparison} - {metric}",
                            line=dict(color=color),
                            showlegend=(j == 0)
                        ),
                        row=row, col=col
                    )
                    plot_created = True
    
    if not plot_created:
        fig.add_annotation(text="No cross-correlation data available", 
                          xref="paper", yref="paper", x=0.5, y=0.5)
    
    fig.update_layout(
        height=800,
        title="Cross-Correlation Functions (Lead-Lag Analysis)",
        showlegend=True
    )
    
    # Add zero line
    for row in [1, 2]:
        for col in [1, 2]:
            fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5, row=row, col=col)
    
    return fig


def create_rolling_correlation_plot(rolling_corr: dict) -> go.Figure:
    """Create rolling correlation time series plots."""
    
    fig = go.Figure()
    
    colors = px.colors.qualitative.Set1
    plot_created = False
    
    for i, (comparison, metrics) in enumerate(rolling_corr['time_series'].items()):
        color = colors[i % len(colors)]
        
        for metric, time_data in metrics.items():
            if time_data['dates'] and time_data['correlations']:
                fig.add_trace(
                    go.Scatter(
                        x=time_data['dates'],
                        y=time_data['correlations'],
                        mode='lines+markers',
                        name=f"{comparison} - {metric}",
                        line=dict(color=color),
                        hovertemplate=f"<b>{comparison}</b><br>" +
                                    f"Metric: {metric}<br>" +
                                    "Date: %{x}<br>" +
                                    "Correlation: %{y:.3f}<extra></extra>"
                    )
                )
                plot_created = True
    
    if not plot_created:
        fig.add_annotation(text="No rolling correlation data available", 
                          xref="paper", yref="paper", x=0.5, y=0.5)
        fig.update_layout(title="Rolling Correlations - No Data Available")
    else:
        fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
        fig.add_hline(y=0.5, line_dash="dot", line_color="green", opacity=0.5)
        fig.add_hline(y=-0.5, line_dash="dot", line_color="red", opacity=0.5)
        
        fig.update_layout(
            title="Rolling Correlations Over Time (6-Month Window)",
            xaxis_title="Date",
            yaxis_title="Correlation Coefficient",
            height=600,
            hovermode='x unified'
        )
    
    return fig


def create_lead_lag_analysis_plot(temporal_corr: dict) -> go.Figure:
    """Create lead-lag analysis visualization."""
    
    lead_lag_data = temporal_corr['lead_lag_analysis']
    
    # Prepare data for visualization
    all_relationships = []
    
    for relationship in lead_lag_data.get('synchronous_relationships', []):
        all_relationships.append({
            'type': 'Synchronous',
            'comparison': relationship['comparison'],
            'metric': relationship['metric'],
            'lag': 0,
            'correlation': relationship['correlation']
        })
    
    for relationship in lead_lag_data.get('uk_leading_patterns', []):
        all_relationships.append({
            'type': 'UK Leading',
            'comparison': relationship['comparison'],
            'metric': relationship['metric'],
            'lag': -relationship['lag'],
            'correlation': relationship['correlation']
        })
    
    for relationship in lead_lag_data.get('us_leading_patterns', []):
        all_relationships.append({
            'type': 'US Leading',
            'comparison': relationship['comparison'],
            'metric': relationship['metric'],
            'lag': relationship['lag'],
            'correlation': relationship['correlation']
        })
    
    if not all_relationships:
        fig = go.Figure()
        fig.add_annotation(text="No lead-lag relationships detected", 
                          xref="paper", yref="paper", x=0.5, y=0.5)
        fig.update_layout(title="Lead-Lag Analysis - No Data Available")
        return fig
    
    df = pd.DataFrame(all_relationships)
    
    # Create scatter plot
    fig = px.scatter(
        df,
        x='lag',
        y='correlation',
        color='type',
        size=abs(df['correlation']),
        hover_data=['comparison', 'metric'],
        title="Lead-Lag Relationship Analysis"
    )
    
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    fig.add_vline(x=0, line_dash="dash", line_color="gray", opacity=0.5)
    
    fig.update_layout(
        xaxis_title="Lag (months) - Negative=UK Leading, Positive=US Leading",
        yaxis_title="Correlation Coefficient",
        height=600
    )
    
    return fig


def create_correlation_dashboard(results: dict) -> go.Figure:
    """Create comprehensive correlation dashboard."""
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=[
            "Correlation Strength Distribution",
            "Temporal Relationship Summary", 
            "Data Coverage Overview",
            "Key Insights Summary"
        ],
        specs=[[{"type": "histogram"}, {"type": "bar"}],
               [{"type": "scatter"}, {"type": "table"}]]
    )
    
    # 1. Correlation strength distribution
    all_correlations = []
    basic_corr = results['basic_correlations']
    
    for method in ['pearson', 'spearman', 'kendall']:
        for comparison, metrics in basic_corr[method].items():
            for metric, corr_data in metrics.items():
                all_correlations.append(abs(corr_data['correlation']))
    
    if all_correlations:
        fig.add_trace(
            go.Histogram(
                x=all_correlations,
                nbinsx=20,
                name="Correlation Distribution",
                opacity=0.7
            ),
            row=1, col=1
        )
    
    # 2. Lead-lag summary
    lead_lag = results['temporal_correlations']['lead_lag_analysis']
    if lead_lag:
        categories = ['Synchronous', 'UK Leading', 'US Leading']
        counts = [
            len(lead_lag.get('synchronous_relationships', [])),
            len(lead_lag.get('uk_leading_patterns', [])),
            len(lead_lag.get('us_leading_patterns', []))
        ]
        
        fig.add_trace(
            go.Bar(x=categories, y=counts, name="Relationship Types"),
            row=1, col=2
        )
    
    # 3. Data coverage
    data_summary = results['data_summary']
    fig.add_trace(
        go.Scatter(
            x=['UK Start', 'Overlap Start', 'Overlap End', 'US End'],
            y=[1, 1, 1, 1],
            mode='markers+text',
            text=[
                data_summary['uk_date_range'].split(' to ')[0],
                data_summary['overlap_periods'][0] if data_summary['overlap_periods'] else 'N/A',
                data_summary['overlap_periods'][-1] if data_summary['overlap_periods'] else 'N/A',
                data_summary['us_date_range'].split(' to ')[1]
            ],
            textposition="top center",
            name="Timeline"
        ),
        row=2, col=1
    )
    
    # 4. Key insights table
    insights = []
    sector_insights = results['sector_insights']
    
    insights.append(["Total Records", str(data_summary['total_records'])])
    insights.append(["Common Periods", str(data_summary['common_periods'])])
    insights.append(["Strongest Correlations", str(len(basic_corr['summary'].get('strongest_correlations', [])))])
    insights.append(["Significant Correlations", str(len(basic_corr['summary'].get('significant_correlations', [])))])
    insights.append(["Forecasting Potential", sector_insights['forecasting_insights'].get('cross_country_predictability', 'Unknown')])
    
    fig.add_trace(
        go.Table(
            header=dict(values=["Metric", "Value"]),
            cells=dict(values=list(zip(*insights)))
        ),
        row=2, col=2
    )
    
    fig.update_layout(
        height=800,
        title="UK vs US Retail Correlation Analysis Dashboard",
        showlegend=False
    )
    
    return fig


def generate_correlation_report(results: dict, output_path: str):
    """Generate comprehensive correlation analysis report."""
    
    report_lines = []
    
    # Header
    report_lines.extend([
        "# UK vs US Retail Correlation Analysis Report",
        "",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Executive Summary",
        "",
    ])
    
    # Data overview
    data_summary = results['data_summary']
    report_lines.extend([
        "### Data Coverage",
        "",
        f"- **Total Records:** {data_summary['total_records']:,}",
        f"- **Common Analysis Periods:** {data_summary['common_periods']}",
        f"- **UK Date Range:** {data_summary['uk_date_range']}",
        f"- **US Date Range:** {data_summary['us_date_range']}",
        f"- **Overlap Analysis Period:** {data_summary['overlap_periods'][0] if data_summary['overlap_periods'] else 'None'} to {data_summary['overlap_periods'][-1] if data_summary['overlap_periods'] else 'None'}",
        "",
    ])
    
    # Basic correlation results
    basic_corr = results['basic_correlations']['summary']
    report_lines.extend([
        "## Basic Correlation Analysis",
        "",
        f"- **Strong Correlations (|r| > 0.7):** {len(basic_corr.get('strongest_correlations', []))}",
        f"- **Significant Correlations (p < 0.05):** {len(basic_corr.get('significant_correlations', []))}",
        "",
    ])
    
    # Significant correlations details
    if basic_corr.get('significant_correlations'):
        report_lines.extend([
            "### Significant Correlations Detected",
            "",
            "| Comparison | Metric | Method | Correlation | P-Value |",
            "|------------|--------|--------|-------------|---------|"
        ])
        
        for corr in basic_corr['significant_correlations'][:10]:  # Top 10
            report_lines.append(
                f"| {corr['comparison']} | {corr['metric']} | {corr['method']} | "
                f"{corr['correlation']:.3f} | {corr['p_value']:.4f} |"
            )
        
        report_lines.append("")
    
    # Temporal correlation analysis
    temporal_results = results['temporal_correlations']['lead_lag_analysis']
    if temporal_results:
        report_lines.extend([
            "## Temporal Relationship Analysis",
            "",
        ])
        
        summary_stats = temporal_results.get('summary_statistics', {})
        if summary_stats:
            report_lines.extend([
                f"- **Mean Lag:** {summary_stats.get('mean_lag', 0):.1f} months",
                f"- **Dominant Pattern:** {summary_stats.get('dominant_pattern', 'Unknown')}",
                f"- **Significant Relationships:** {summary_stats.get('significant_relationships_count', 0)}",
                "",
            ])
        
        # Synchronous relationships
        sync_rels = temporal_results.get('synchronous_relationships', [])
        if sync_rels:
            report_lines.extend([
                "### Synchronous Relationships",
                "",
            ])
            for rel in sync_rels:
                report_lines.append(f"- **{rel['comparison']}** ({rel['metric']}): r = {rel['correlation']:.3f}")
            report_lines.append("")
        
        # Leading patterns
        uk_leading = temporal_results.get('uk_leading_patterns', [])
        us_leading = temporal_results.get('us_leading_patterns', [])
        
        if uk_leading:
            report_lines.extend([
                "### UK Leading Patterns",
                "",
            ])
            for rel in uk_leading:
                report_lines.append(f"- **{rel['comparison']}** ({rel['metric']}): UK leads by {rel['lag']} months (r = {rel['correlation']:.3f})")
            report_lines.append("")
        
        if us_leading:
            report_lines.extend([
                "### US Leading Patterns", 
                "",
            ])
            for rel in us_leading:
                report_lines.append(f"- **{rel['comparison']}** ({rel['metric']}): US leads by {rel['lag']} months (r = {rel['correlation']:.3f})")
            report_lines.append("")
    
    # Rolling correlation insights
    rolling_results = results['rolling_correlations']
    if rolling_results.get('correlation_stability'):
        report_lines.extend([
            "## Rolling Correlation Analysis",
            "",
            "### Correlation Stability Assessment",
            "",
        ])
        
        for relationship, stability in rolling_results['correlation_stability'].items():
            stability_score = stability['stability_score']
            stability_level = 'High' if stability_score > 0.8 else 'Medium' if stability_score > 0.5 else 'Low'
            
            report_lines.extend([
                f"**{relationship}:**",
                f"- Stability Level: {stability_level} (Score: {stability_score:.3f})",
                f"- Correlation Range: {stability['range']:.3f}",
                f"- Trend: {stability['trend']}",
                "",
            ])
    
    # Sector insights
    sector_insights = results['sector_insights']
    report_lines.extend([
        "## Sector-Specific Insights",
        "",
    ])
    
    # Available metrics comparison
    metric_comparison = sector_insights['metric_comparisons']
    report_lines.extend([
        "### Available Metrics",
        "",
        f"- **UK Metrics:** {', '.join(metric_comparison['available_uk_metrics'])}",
        f"- **US Metrics:** {', '.join(metric_comparison['available_us_metrics'])}",
        "",
    ])
    
    # Comparison feasibility
    feasibility = metric_comparison['comparison_feasibility']
    if feasibility['direct_comparisons']:
        report_lines.extend([
            "**Direct Comparisons Available:**",
            "",
        ])
        for metric in feasibility['direct_comparisons']:
            report_lines.append(f"- {metric}")
        report_lines.append("")
    
    if feasibility['proxy_comparisons']:
        report_lines.extend([
            "**Proxy Comparisons:**",
            "",
        ])
        for proxy in feasibility['proxy_comparisons']:
            report_lines.append(f"- {proxy['uk_metric']} (UK) vs {proxy['us_metric']} (US): {proxy['relationship_type']}")
        report_lines.append("")
    
    if feasibility['limitations']:
        report_lines.extend([
            "**Analysis Limitations:**",
            "",
        ])
        for limitation in feasibility['limitations']:
            report_lines.append(f"- {limitation}")
        report_lines.append("")
    
    # Economic interpretation
    if 'economic_implications' in sector_insights:
        econ_implications = sector_insights['economic_implications']
        report_lines.extend([
            "### Economic Interpretation",
            "",
            f"- **Relationship Type:** {econ_implications['relationship_type']}",
            f"- **Interpretation:** {econ_implications['interpretation']}",
            f"- **Correlation Meaning:** {econ_implications['correlation_meaning']}",
            f"- **Limitations:** {econ_implications['limitations']}",
            "",
        ])
    
    # Forecasting implications
    forecasting_insights = sector_insights['forecasting_insights']
    report_lines.extend([
        "## Forecasting Implications",
        "",
        f"- **Cross-Country Predictability:** {forecasting_insights['cross_country_predictability']}",
        f"- **Recommended Approach:** {forecasting_insights['recommended_approach']}",
        "",
    ])
    
    if forecasting_insights.get('strongest_relationships'):
        report_lines.extend([
            "**Strongest Relationships for Forecasting:**",
            "",
        ])
        for rel in forecasting_insights['strongest_relationships']:
            report_lines.append(f"- {rel['relationship']}: {rel['correlation']:.3f} ({rel['method']})")
        report_lines.append("")
    
    # Key recommendations
    report_lines.extend([
        "## Key Recommendations",
        "",
        "### For Forecasting Model Development",
        "",
    ])
    
    # Generate recommendations based on findings
    recommendations = []
    
    if len(basic_corr.get('significant_correlations', [])) > 0:
        recommendations.append("Consider multivariate forecasting models that incorporate both UK and US patterns")
        recommendations.append("Implement cross-validation with temporal splits to validate cross-country predictability")
    else:
        recommendations.append("Develop independent forecasting models for UK and US markets")
        recommendations.append("Focus on market-specific factors rather than cross-country relationships")
    
    if temporal_results and temporal_results.get('summary_statistics', {}).get('significant_relationships_count', 0) > 0:
        dominant = temporal_results['summary_statistics'].get('dominant_pattern', '')
        if dominant == 'US Leading':
            recommendations.append("US retail patterns may provide early indicators for UK market movements")
        elif dominant == 'UK Leading':
            recommendations.append("UK retail patterns may provide early indicators for US market movements")
        else:
            recommendations.append("Markets appear to move synchronously - consider simultaneous modeling approaches")
    
    recommendations.extend([
        "Monitor correlation stability over time using rolling correlation analysis",
        "Validate model assumptions with out-of-sample testing on recent periods",
        "Consider regime-switching models if correlation patterns change significantly over time"
    ])
    
    for rec in recommendations:
        report_lines.append(f"- {rec}")
    
    report_lines.extend([
        "",
        "### Data Quality and Analysis Considerations",
        "",
        "- Different metric types (volume vs value) may limit direct comparability",
        "- Limited temporal overlap requires careful validation of correlation estimates",
        "- Consider seasonal adjustments when interpreting correlation patterns",
        "- Monitor for structural breaks that could affect correlation stability",
        "",
        "---",
        "",
        "*This report was automatically generated by the Retail Correlation Analysis Pipeline.*"
    ])
    
    # Write report to file
    with open(output_path, 'w') as f:
        f.write('\n'.join(report_lines))


def main():
    """Main execution function."""
    logger = setup_logging()
    logger.info("Starting comprehensive correlation analysis")
    
    # Paths
    data_path = project_root / 'data' / 'processed' / 'harmonized' / 'fact_retail_harmonized.parquet'
    output_dir = project_root / 'data' / 'processed' / 'correlation_analysis'
    output_dir.mkdir(exist_ok=True)
    
    try:
        # Run comprehensive analysis
        logger.info("Running comprehensive correlation analysis")
        results = comprehensive_correlation_analysis(str(data_path), str(output_dir))
        
        # Create visualizations
        logger.info("Creating correlation visualizations")
        visualizations = create_correlation_visualizations(results, output_dir)
        
        # Generate report
        logger.info("Generating correlation analysis report")
        report_path = output_dir / 'correlation_analysis_report.md'
        generate_correlation_report(results, str(report_path))
        
        # Save results as JSON (simplified version)
        logger.info("Saving analysis results")
        # Create simplified version for JSON serialization
        simplified_results = {
            'data_summary': results['data_summary'],
            'basic_correlations_summary': results['basic_correlations']['summary'],
            'sector_insights': results['sector_insights']
        }
        
        with open(output_dir / 'correlation_results_summary.json', 'w') as f:
            json.dump(simplified_results, f, indent=2, default=str)
        
        # Summary statistics
        basic_summary = results['basic_correlations']['summary']
        temporal_summary = results['temporal_correlations']['lead_lag_analysis'].get('summary_statistics', {})
        
        logger.info("Correlation Analysis Summary:")
        logger.info(f"  - Total data records: {results['data_summary']['total_records']}")
        logger.info(f"  - Common analysis periods: {results['data_summary']['common_periods']}")
        logger.info(f"  - Strong correlations (|r| > 0.7): {len(basic_summary.get('strongest_correlations', []))}")
        logger.info(f"  - Significant correlations (p < 0.05): {len(basic_summary.get('significant_correlations', []))}")
        logger.info(f"  - Dominant temporal pattern: {temporal_summary.get('dominant_pattern', 'Unknown')}")
        logger.info(f"  - Cross-country predictability: {results['sector_insights']['forecasting_insights']['cross_country_predictability']}")
        
        logger.info(f"Report saved to: {report_path}")
        logger.info(f"Visualizations saved to: {output_dir / 'visualizations'}")
        logger.info("Correlation analysis completed successfully")
        
    except Exception as e:
        logger.error(f"Error during correlation analysis: {str(e)}")
        raise


if __name__ == "__main__":
    main()