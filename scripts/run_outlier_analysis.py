#!/usr/bin/env python3
"""
Run comprehensive outlier detection and treatment analysis.
"""

import sys
import logging
from pathlib import Path
from datetime import datetime
import pandas as pd
import numpy as np

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from analysis.outlier_detection import comprehensive_outlier_analysis, RetailOutlierDetector


def setup_logging():
    """Setup logging configuration."""
    log_dir = project_root / 'logs'
    log_dir.mkdir(exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_dir / 'outlier_analysis.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


def generate_outlier_report(results: dict, output_path: str):
    """Generate comprehensive outlier analysis report."""
    
    report_lines = []
    
    # Header
    report_lines.extend([
        "# Outlier Detection and Treatment Analysis Report",
        "",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Executive Summary",
        "",
    ])
    
    # Impact analysis summary
    impact = results['impact_analysis']['summary']
    consensus_outliers = results['consensus_outliers']
    
    report_lines.extend([
        "### Outlier Detection Summary",
        "",
        f"- **Total Outliers Detected:** {impact.get('total_outliers', 0)}",
        f"- **Countries Affected:** {impact.get('countries_affected', 0)}",
        f"- **Series Affected:** {impact.get('series_affected', 0)}",
        f"- **Outlier Percentage:** {impact.get('outlier_percentage', 0):.2f}%",
        f"- **Impact Severity:** {impact.get('impact_severity', 'LOW')}",
        "",
    ])
    
    # Detailed outlier analysis
    if len(consensus_outliers) > 0:
        report_lines.extend([
            "### Detected Outliers (Consensus Method)",
            "",
            "| Country | Series | Period | Methods | Value | MoM % | YoY % |",
            "|---------|--------|--------|---------|-------|-------|-------|",
        ])
        
        for _, outlier in consensus_outliers.iterrows():
            period_str = outlier['period'].strftime('%Y-%m') if pd.notna(outlier['period']) else 'N/A'
            methods = outlier.get('consensus_methods', 'N/A')
            value = f"{outlier['value_native']:.2f}" if pd.notna(outlier['value_native']) else 'N/A'
            mom = f"{outlier['mom_pct']:.4f}" if pd.notna(outlier['mom_pct']) else 'N/A'
            yoy = f"{outlier['yoy_pct']:.4f}" if pd.notna(outlier['yoy_pct']) else 'N/A'
            
            report_lines.append(
                f"| {outlier['country']} | {outlier['series_kind']} | {period_str} | "
                f"{methods} | {value} | {mom} | {yoy} |"
            )
        
        report_lines.append("")
    
    # Impact analysis by country/series
    country_series_impact = results['impact_analysis']['by_country_series']
    if country_series_impact:
        report_lines.extend([
            "### Impact Analysis by Country and Series",
            "",
        ])
        
        for country, series_dict in country_series_impact.items():
            report_lines.extend([
                f"#### {country}",
                "",
            ])
            
            for series, impact_data in series_dict.items():
                report_lines.extend([
                    f"**{series.replace('_', ' ').title()}:**",
                    f"- Outlier Count: {impact_data['outlier_count']}",
                    f"- Outlier Percentage: {impact_data['outlier_percentage']:.1f}%",
                    f"- Periods Affected: {', '.join(impact_data['periods_affected'])}",
                    "",
                ])
    
    # Temporal analysis
    temporal = results['impact_analysis']['temporal_analysis']
    if temporal:
        report_lines.extend([
            "### Temporal Clustering Analysis",
            "",
            f"- **Months with Outliers:** {temporal.get('months_with_outliers', 0)}",
            f"- **Max Outliers per Month:** {temporal.get('max_outliers_per_month', 0)}",
        ])
        
        clustered = temporal.get('clustered_periods', {})
        if clustered:
            report_lines.extend([
                "- **Clustered Periods:** Months with multiple outliers",
            ])
            for period, count in clustered.items():
                report_lines.append(f"  - {period}: {count} outliers")
        
        report_lines.append("")
    
    # Treatment analysis
    treatment_results = results['treatment_results']
    if treatment_results:
        report_lines.extend([
            "## Treatment Method Analysis",
            "",
        ])
        
        for method, treatment_data in treatment_results.items():
            validation = treatment_data['validation']
            integrity = validation['data_integrity']
            
            report_lines.extend([
                f"### {method.title()} Treatment",
                "",
                f"- **Records Affected:** {integrity['records_changed']}",
                f"- **Data Loss Percentage:** {integrity['data_loss_percentage']:.2f}%",
                "",
            ])
            
            # Statistical changes
            stat_changes = validation.get('statistical_changes', {})
            if stat_changes:
                report_lines.extend([
                    "**Statistical Changes:**",
                    "",
                ])
                
                for metric, changes in stat_changes.items():
                    report_lines.extend([
                        f"- **{metric.replace('_', ' ').title()}:**",
                        f"  - Mean Change: {changes.get('mean_change', 0):.6f}",
                        f"  - Std Change: {changes.get('std_change', 0):.6f}",
                        f"  - Outlier Reduction: {changes.get('outlier_reduction', 0)}",
                        "",
                    ])
    
    # Recommendations
    recommendation = results['recommendation']
    report_lines.extend([
        "## Recommendations",
        "",
        f"### Recommended Treatment Method: **{recommendation['recommended_method'].title()}**",
        "",
        "**Reasoning:**",
    ])
    
    for reason in recommendation['reasoning']:
        report_lines.append(f"- {reason}")
    
    if recommendation['alternative_methods']:
        report_lines.extend([
            "",
            "**Alternative Methods:**",
        ])
        for method in recommendation['alternative_methods']:
            report_lines.append(f"- {method.title()}")
    
    report_lines.extend([
        "",
        "### Model Training Considerations",
        "",
    ])
    
    for note in recommendation['model_training_notes']:
        report_lines.append(f"- {note}")
    
    # Method comparison
    if len(treatment_results) > 1:
        report_lines.extend([
            "",
            "### Treatment Method Comparison",
            "",
            "| Method | Data Loss % | Mean Change (Value) | Std Change (Value) | Outlier Reduction |",
            "|--------|-------------|--------------------|--------------------|------------------|",
        ])
        
        for method, treatment_data in treatment_results.items():
            validation = treatment_data['validation']
            integrity = validation['data_integrity']
            data_loss = integrity['data_loss_percentage']
            
            stat_changes = validation.get('statistical_changes', {})
            value_changes = stat_changes.get('value_native', {})
            mean_change = value_changes.get('mean_change', 0)
            std_change = value_changes.get('std_change', 0)
            outlier_reduction = value_changes.get('outlier_reduction', 0)
            
            report_lines.append(
                f"| {method.title()} | {data_loss:.2f}% | {mean_change:.2f} | "
                f"{std_change:.2f} | {outlier_reduction} |"
            )
    
    report_lines.extend([
        "",
        "## Technical Details",
        "",
        "### Detection Methods Used",
        "",
        "1. **IQR Method:** Interquartile Range with 1.5x threshold",
        "2. **Z-Score Method:** Standard deviation with 2.5σ threshold", 
        "3. **Isolation Forest:** Multivariate anomaly detection",
        "4. **Seasonal Method:** Seasonal baseline comparison",
        "",
        "### Consensus Criteria",
        "",
        "- Outliers flagged by ≥2 methods are included in final analysis",
        "- Multiple detection methods reduce false positives",
        "- Temporal and magnitude analysis informs treatment decisions",
        "",
        "---",
        "",
        "*This report was automatically generated by the Retail Data Outlier Analysis Pipeline.*"
    ])
    
    # Write report to file
    with open(output_path, 'w') as f:
        f.write('\n'.join(report_lines))


def main():
    """Main execution function."""
    logger = setup_logging()
    logger.info("Starting outlier detection and treatment analysis")
    
    # Paths
    data_path = project_root / 'data' / 'processed' / 'harmonized' / 'fact_retail_harmonized.parquet'
    output_dir = project_root / 'data' / 'processed' / 'outlier_analysis'
    output_dir.mkdir(exist_ok=True)
    
    try:
        # Run comprehensive analysis
        logger.info("Running comprehensive outlier analysis")
        results = comprehensive_outlier_analysis(str(data_path), str(output_dir))
        
        # Generate report
        logger.info("Generating outlier analysis report")
        report_path = output_dir / 'outlier_analysis_report.md'
        generate_outlier_report(results, str(report_path))
        
        # Save treated datasets
        logger.info("Saving treated datasets")
        for method, treatment_data in results['treatment_results'].items():
            treated_data = treatment_data['treated_data']
            output_path = output_dir / f'fact_retail_harmonized_{method}.parquet'
            treated_data.to_parquet(output_path, index=False)
            logger.info(f"Saved {method} treated dataset: {output_path}")
        
        # Summary statistics
        consensus_outliers = results['consensus_outliers']
        impact = results['impact_analysis']['summary']
        
        logger.info("Outlier Analysis Summary:")
        logger.info(f"  - Total outliers detected: {len(consensus_outliers)}")
        logger.info(f"  - Impact severity: {impact.get('impact_severity', 'LOW')}")
        logger.info(f"  - Outlier percentage: {impact.get('outlier_percentage', 0):.2f}%")
        logger.info(f"  - Recommended treatment: {results['recommendation']['recommended_method']}")
        
        # Show outlier details
        if len(consensus_outliers) > 0:
            logger.info("  - Detected outliers:")
            for _, outlier in consensus_outliers.iterrows():
                period_str = outlier['period'].strftime('%Y-%m')
                methods = outlier.get('consensus_methods', 'N/A')
                logger.info(f"    * {outlier['country']} {outlier['series_kind']} {period_str} ({methods})")
        
        logger.info(f"Report saved to: {report_path}")
        logger.info("Outlier analysis completed successfully")
        
    except Exception as e:
        logger.error(f"Error during outlier analysis: {str(e)}")
        raise


if __name__ == "__main__":
    main()