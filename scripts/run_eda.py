#!/usr/bin/env python3
"""
Run Exploratory Data Analysis (EDA) on harmonized retail data.
"""

import sys
import json
import logging
from pathlib import Path
from datetime import datetime
import pandas as pd

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from analysis.descriptive_stats import analyze_retail_data, RetailDataAnalyzer
from analysis.visualizations import create_all_visualizations, RetailDataVisualizer


def setup_logging():
    """Setup logging configuration."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(project_root / 'logs' / 'eda.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


def generate_eda_report(analysis_results: dict, output_path: str):
    """
    Generate comprehensive EDA report in markdown format.
    
    Args:
        analysis_results: Results from analyze_retail_data function
        output_path: Path to save the report
    """
    report_lines = []
    
    # Header
    report_lines.extend([
        "# Exploratory Data Analysis Report",
        "",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Executive Summary",
        "",
    ])
    
    # Data summary
    summary = analysis_results['summary']
    report_lines.extend([
        "### Data Overview",
        "",
        f"- **Total Observations:** {summary['total_observations']:,}",
        f"- **Countries:** {', '.join(summary['countries'])}",
        f"- **Series Types:** {', '.join(summary['series_kinds'])}",
        f"- **Date Range:** {summary['date_range']['start']} to {summary['date_range']['end']}",
        f"- **Total Months:** {summary['date_range']['total_months']}",
        f"- **Seasonal Adjustment:** {', '.join(summary['seasonal_adjustment'])}",
        "",
    ])
    
    # Data completeness
    report_lines.extend([
        "### Data Completeness",
        "",
        "| Country | Series | Observations | Date Range | Missing Native | Missing YoY |",
        "|---------|--------|-------------|------------|----------------|-------------|",
    ])
    
    for item in summary['data_completeness']:
        report_lines.append(
            f"| {item['country']} | {item['series_kind']} | {item['observations']} | "
            f"{item['date_range']} | {item['missing_native']} | {item['missing_yoy']} |"
        )
    
    report_lines.extend(["", "### Missing Values Summary", ""])
    for metric, count in summary['missing_values'].items():
        if count > 0:
            report_lines.append(f"- **{metric}:** {count} missing values")
    
    # Descriptive statistics
    report_lines.extend([
        "",
        "## Descriptive Statistics",
        "",
        "### Overall Statistics",
        "",
    ])
    
    overall_stats = analysis_results['descriptive_stats']['overall']
    for metric in overall_stats.columns:
        if not overall_stats[metric].isna().all():
            report_lines.extend([
                f"#### {metric.replace('_', ' ').title()}",
                "",
                f"- **Mean:** {overall_stats[metric]['mean']:.4f}",
                f"- **Std:** {overall_stats[metric]['std']:.4f}",
                f"- **Min:** {overall_stats[metric]['min']:.4f}",
                f"- **Max:** {overall_stats[metric]['max']:.4f}",
                "",
            ])
    
    # Trend analysis
    report_lines.extend([
        "## Trend Analysis",
        "",
    ])
    
    trends = analysis_results['trends']
    for country in trends:
        report_lines.extend([
            f"### {country}",
            "",
        ])
        
        for series, trend_data in trends[country].items():
            if trend_data:  # Check if trend data exists
                report_lines.extend([
                    f"#### {series.replace('_', ' ').title()}",
                    "",
                    f"- **Total Growth Rate:** {trend_data['total_growth_rate']:.2%}",
                    f"- **Average MoM Growth:** {trend_data.get('avg_mom_growth', 'N/A'):.4f}" if trend_data.get('avg_mom_growth') else "- **Average MoM Growth:** N/A",
                    f"- **Average YoY Growth:** {trend_data.get('avg_yoy_growth', 'N/A'):.4f}" if trend_data.get('avg_yoy_growth') else "- **Average YoY Growth:** N/A",
                    f"- **MoM Volatility:** {trend_data.get('mom_volatility', 'N/A'):.4f}" if trend_data.get('mom_volatility') else "- **MoM Volatility:** N/A",
                    f"- **YoY Volatility:** {trend_data.get('yoy_volatility', 'N/A'):.4f}" if trend_data.get('yoy_volatility') else "- **YoY Volatility:** N/A",
                    f"- **Observations:** {trend_data['observations']}",
                    f"- **Value Range:** {trend_data['min_value']:.2f} to {trend_data['max_value']:.2f}",
                    "",
                ])
    
    # Seasonality analysis
    report_lines.extend([
        "## Seasonality Analysis",
        "",
        "### Seasonal Coefficients",
        "",
        "Monthly seasonal coefficients (ratio to annual average):",
        "",
    ])
    
    seasonal_coeffs = analysis_results['seasonality']['seasonal_coefficients']
    for country in seasonal_coeffs:
        report_lines.extend([
            f"#### {country}",
            "",
        ])
        for series, coeffs in seasonal_coeffs[country].items():
            if coeffs:  # Check if coefficients exist
                report_lines.extend([
                    f"**{series.replace('_', ' ').title()}:**",
                    "",
                ])
                # Create a table for monthly coefficients
                months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                         'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
                report_lines.append("| " + " | ".join(months) + " |")
                report_lines.append("|" + "---|" * 12)
                
                values = []
                for i in range(1, 13):
                    if i in coeffs:
                        values.append(f"{coeffs[i]:.3f}")
                    else:
                        values.append("N/A")
                
                report_lines.extend([
                    "| " + " | ".join(values) + " |",
                    "",
                ])
    
    # Correlation analysis
    report_lines.extend([
        "## Correlation Analysis",
        "",
        "Cross-country correlations between UK and US series:",
        "",
    ])
    
    correlations = analysis_results['correlations']
    for uk_series in correlations:
        for us_series, corr_data in correlations[uk_series].items():
            if corr_data and corr_data['common_periods'] > 3:  # Only show meaningful correlations
                report_lines.extend([
                    f"### {uk_series.replace('_', ' ').title()} (UK) vs {us_series.replace('_', ' ').title()} (US)",
                    "",
                    f"- **Native Values Correlation:** {corr_data['value_native']:.3f}",
                    f"- **MoM Growth Correlation:** {corr_data['mom_pct']:.3f}",
                    f"- **YoY Growth Correlation:** {corr_data['yoy_pct']:.3f}",
                    f"- **Common Periods:** {corr_data['common_periods']}",
                    f"- **Period Range:** {corr_data['period_range']}",
                    "",
                ])
    
    # Outlier analysis
    report_lines.extend([
        "## Outlier Analysis",
        "",
        "Outliers detected using IQR method (1.5 * IQR threshold):",
        "",
    ])
    
    outliers = analysis_results['outliers']
    outlier_count = 0
    for country in outliers:
        for series in outliers[country]:
            if len(outliers[country][series]) > 0:
                outlier_count += len(outliers[country][series])
                report_lines.extend([
                    f"### {country} - {series.replace('_', ' ').title()}",
                    "",
                    f"**{len(outliers[country][series])} outliers detected:**",
                    "",
                ])
                
                # Show top 5 outliers
                top_outliers = outliers[country][series].head(5)
                for _, row in top_outliers.iterrows():
                    outlier_types = []
                    for col in top_outliers.columns:
                        if col.endswith('_outlier') and row[col]:
                            outlier_types.append(col.replace('_outlier', ''))
                    
                    report_lines.append(
                        f"- **{row['period_str']}:** {', '.join(outlier_types)} outlier "
                        f"(Value: {row['value_native']:.2f}, "
                        f"MoM: {row['mom_pct']:.3f}, YoY: {row['yoy_pct']:.3f})"
                    )
                
                report_lines.append("")
    
    if outlier_count == 0:
        report_lines.append("No significant outliers detected in the dataset.")
    
    # Key insights and recommendations
    report_lines.extend([
        "",
        "## Key Insights and Recommendations",
        "",
        "### Main Findings",
        "",
    ])
    
    # Generate insights based on the analysis
    insights = []
    
    # Data quality insights
    total_missing = sum(summary['missing_values'].values())
    if total_missing > 0:
        insights.append(f"Data quality concern: {total_missing} missing values detected across metrics")
    
    # Correlation insights
    high_correlations = []
    for uk_series in correlations:
        for us_series, corr_data in correlations[uk_series].items():
            if corr_data and abs(corr_data.get('value_native', 0)) > 0.7:
                high_correlations.append((uk_series, us_series, corr_data['value_native']))
    
    if high_correlations:
        insights.append("Strong correlations found between UK and US retail series:")
        for uk_s, us_s, corr in high_correlations:
            insights.append(f"  - {uk_s} (UK) vs {us_s} (US): {corr:.3f}")
    
    # Volatility insights
    for country in trends:
        for series, trend_data in trends[country].items():
            if trend_data and trend_data.get('mom_volatility'):
                if trend_data['mom_volatility'] > 0.05:  # 5% MoM volatility threshold
                    insights.append(f"High volatility detected in {country} {series}: {trend_data['mom_volatility']:.3f} MoM std dev")
    
    if not insights:
        insights.append("Dataset appears to be well-structured with normal retail patterns")
    
    for insight in insights:
        report_lines.append(f"- {insight}")
    
    report_lines.extend([
        "",
        "### Recommendations for Modeling",
        "",
        "1. **Seasonality:** Consider seasonal adjustments or seasonal components in forecasting models",
        "2. **Outliers:** Investigate identified outliers for data quality or external events",
        "3. **Correlations:** Leverage cross-country correlations for multivariate forecasting",
        "4. **Missing Data:** Address missing values before model training",
        "5. **Volatility:** Use appropriate confidence intervals reflecting observed volatility",
        "",
        "---",
        "",
        "*This report was automatically generated by the Retail Data Analysis Pipeline.*"
    ])
    
    # Write report to file
    with open(output_path, 'w') as f:
        f.write('\n'.join(report_lines))


def main():
    """Main execution function."""
    logger = setup_logging()
    logger.info("Starting EDA analysis")
    
    # Paths
    data_path = project_root / 'data' / 'processed' / 'harmonized' / 'fact_retail_harmonized.parquet'
    output_dir = project_root / 'data' / 'processed' / 'eda_outputs'
    output_dir.mkdir(exist_ok=True)
    
    # Create visualization output directory
    viz_dir = output_dir / 'visualizations'
    viz_dir.mkdir(exist_ok=True)
    
    try:
        # Run descriptive analysis
        logger.info("Running descriptive statistics analysis")
        analysis_results = analyze_retail_data(str(data_path))
        
        # Save analysis results summary (skip full JSON due to complexity)
        summary_path = output_dir / 'analysis_summary.txt'
        with open(summary_path, 'w') as f:
            f.write("EDA Analysis Summary\n")
            f.write("===================\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"Total observations: {analysis_results['summary']['total_observations']:,}\n")
            f.write(f"Countries: {', '.join(analysis_results['summary']['countries'])}\n")
            f.write(f"Series types: {', '.join(analysis_results['summary']['series_kinds'])}\n")
            f.write(f"Date range: {analysis_results['summary']['date_range']['start']} to {analysis_results['summary']['date_range']['end']}\n")
            f.write(f"Total months: {analysis_results['summary']['date_range']['total_months']}\n\n")
            
            # Count outliers
            total_outliers = 0
            for country in analysis_results['outliers']:
                for series in analysis_results['outliers'][country]:
                    total_outliers += len(analysis_results['outliers'][country][series])
            f.write(f"Outliers detected: {total_outliers}\n")
        
        logger.info(f"Analysis summary saved to {summary_path}")
        
        # Generate EDA report
        logger.info("Generating EDA report")
        report_path = output_dir / 'eda_report.md'
        generate_eda_report(analysis_results, str(report_path))
        logger.info(f"EDA report saved to {report_path}")
        
        # Create visualizations
        logger.info("Creating visualizations")
        visualizations = create_all_visualizations(str(data_path), str(viz_dir))
        logger.info(f"Created {len(visualizations)} visualizations in {viz_dir}")
        
        # Summary statistics
        logger.info("EDA Analysis Summary:")
        logger.info(f"  - Total observations: {analysis_results['summary']['total_observations']:,}")
        logger.info(f"  - Countries: {', '.join(analysis_results['summary']['countries'])}")
        logger.info(f"  - Series types: {', '.join(analysis_results['summary']['series_kinds'])}")
        logger.info(f"  - Date range: {analysis_results['summary']['date_range']['start']} to {analysis_results['summary']['date_range']['end']}")
        
        # Count outliers
        total_outliers = 0
        for country in analysis_results['outliers']:
            for series in analysis_results['outliers'][country]:
                total_outliers += len(analysis_results['outliers'][country][series])
        logger.info(f"  - Outliers detected: {total_outliers}")
        
        logger.info("EDA analysis completed successfully")
        
    except Exception as e:
        logger.error(f"Error during EDA analysis: {str(e)}")
        raise


if __name__ == "__main__":
    main()