"""
Descriptive statistics and exploratory data analysis for retail data.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class RetailDataAnalyzer:
    """
    Analyzer for retail data descriptive statistics and EDA.
    """
    
    def __init__(self, harmonized_data: pd.DataFrame):
        """
        Initialize analyzer with harmonized retail data.
        
        Args:
            harmonized_data: Harmonized retail data from fact_retail_harmonized
        """
        self.data = harmonized_data.copy()
        self.data['period'] = pd.to_datetime(self.data['period'])
        self._prepare_data()
    
    def _prepare_data(self) -> None:
        """Prepare data for analysis."""
        # Sort by country, series, and period
        self.data = self.data.sort_values(['country', 'series_kind', 'period'])
        
        # Extract time components
        self.data['year'] = self.data['period'].dt.year
        self.data['month'] = self.data['period'].dt.month
        self.data['quarter'] = self.data['period'].dt.quarter
        
        # Create readable date string
        self.data['period_str'] = self.data['period'].dt.strftime('%Y-%m')
        
    def get_data_summary(self) -> Dict[str, Any]:
        """
        Get high-level summary of the dataset.
        
        Returns:
            Dict with data summary information
        """
        summary = {
            'total_observations': len(self.data),
            'countries': sorted(self.data['country'].unique()),
            'series_kinds': sorted(self.data['series_kind'].unique()),
            'date_range': {
                'start': self.data['period'].min().strftime('%Y-%m-%d'),
                'end': self.data['period'].max().strftime('%Y-%m-%d'),
                'total_months': len(self.data['period'].unique())
            },
            'seasonal_adjustment': sorted(self.data['sa_flag'].unique()),
            'missing_values': {
                'value_native': self.data['value_native'].isna().sum(),
                'mom_pct': self.data['mom_pct'].isna().sum(),
                'yoy_pct': self.data['yoy_pct'].isna().sum(),
                'rolling_3m': self.data['rolling_3m'].isna().sum(),
                'rolling_6m': self.data['rolling_6m'].isna().sum(),
                'rolling_12m': self.data['rolling_12m'].isna().sum()
            }
        }
        
        # Data completeness by country and series
        completeness = []
        for country in summary['countries']:
            for series in summary['series_kinds']:
                subset = self.data[
                    (self.data['country'] == country) & 
                    (self.data['series_kind'] == series)
                ]
                if len(subset) > 0:
                    completeness.append({
                        'country': country,
                        'series_kind': series,
                        'observations': len(subset),
                        'date_range': f"{subset['period'].min().strftime('%Y-%m')} to {subset['period'].max().strftime('%Y-%m')}",
                        'missing_native': subset['value_native'].isna().sum(),
                        'missing_yoy': subset['yoy_pct'].isna().sum()
                    })
        
        summary['data_completeness'] = completeness
        return summary
    
    def get_descriptive_statistics(self) -> Dict[str, pd.DataFrame]:
        """
        Calculate descriptive statistics for key metrics.
        
        Returns:
            Dict of DataFrames with descriptive statistics by country/series
        """
        stats = {}
        
        # Overall statistics
        numeric_cols = ['value_native', 'mom_pct', 'yoy_pct', 'rolling_3m', 'rolling_6m', 'rolling_12m']
        stats['overall'] = self.data[numeric_cols].describe()
        
        # By country
        stats['by_country'] = {}
        for country in self.data['country'].unique():
            country_data = self.data[self.data['country'] == country]
            stats['by_country'][country] = country_data[numeric_cols].describe()
        
        # By series kind
        stats['by_series'] = {}
        for series in self.data['series_kind'].unique():
            series_data = self.data[self.data['series_kind'] == series]
            stats['by_series'][series] = series_data[numeric_cols].describe()
        
        # By country and series
        stats['by_country_series'] = {}
        for country in self.data['country'].unique():
            stats['by_country_series'][country] = {}
            for series in self.data['series_kind'].unique():
                subset = self.data[
                    (self.data['country'] == country) & 
                    (self.data['series_kind'] == series)
                ]
                if len(subset) > 0:
                    stats['by_country_series'][country][series] = subset[numeric_cols].describe()
        
        return stats
    
    def analyze_trends(self) -> Dict[str, Any]:
        """
        Analyze trends in the data.
        
        Returns:
            Dict with trend analysis results
        """
        trends = {}
        
        # Calculate trend statistics by country and series
        for country in self.data['country'].unique():
            trends[country] = {}
            for series in self.data['series_kind'].unique():
                subset = self.data[
                    (self.data['country'] == country) & 
                    (self.data['series_kind'] == series)
                ].copy()
                
                if len(subset) < 2:
                    continue
                    
                subset = subset.sort_values('period')
                
                # Calculate growth metrics
                first_value = subset['value_native'].iloc[0]
                last_value = subset['value_native'].iloc[-1]
                total_growth = (last_value - first_value) / first_value if first_value != 0 else 0
                
                # Calculate average growth rates
                avg_mom = subset['mom_pct'].mean() if not subset['mom_pct'].isna().all() else np.nan
                avg_yoy = subset['yoy_pct'].mean() if not subset['yoy_pct'].isna().all() else np.nan
                
                # Volatility metrics
                mom_volatility = subset['mom_pct'].std() if not subset['mom_pct'].isna().all() else np.nan
                yoy_volatility = subset['yoy_pct'].std() if not subset['yoy_pct'].isna().all() else np.nan
                
                trends[country][series] = {
                    'total_growth_rate': total_growth,
                    'avg_mom_growth': avg_mom,
                    'avg_yoy_growth': avg_yoy,
                    'mom_volatility': mom_volatility,
                    'yoy_volatility': yoy_volatility,
                    'observations': len(subset),
                    'first_value': first_value,
                    'last_value': last_value,
                    'max_value': subset['value_native'].max(),
                    'min_value': subset['value_native'].min()
                }
        
        return trends
    
    def analyze_seasonality(self) -> Dict[str, pd.DataFrame]:
        """
        Analyze seasonal patterns in the data.
        
        Returns:
            Dict with seasonal analysis results
        """
        seasonality = {}
        
        # Monthly patterns
        monthly_stats = self.data.groupby(['country', 'series_kind', 'month']).agg({
            'value_native': ['mean', 'std', 'count'],
            'mom_pct': ['mean', 'std'],
            'yoy_pct': ['mean', 'std']
        }).round(4)
        
        seasonality['monthly_patterns'] = monthly_stats
        
        # Quarterly patterns
        quarterly_stats = self.data.groupby(['country', 'series_kind', 'quarter']).agg({
            'value_native': ['mean', 'std', 'count'],
            'mom_pct': ['mean', 'std'],
            'yoy_pct': ['mean', 'std']
        }).round(4)
        
        seasonality['quarterly_patterns'] = quarterly_stats
        
        # Calculate seasonal coefficients (ratio to annual average)
        seasonal_coeffs = {}
        for country in self.data['country'].unique():
            seasonal_coeffs[country] = {}
            for series in self.data['series_kind'].unique():
                subset = self.data[
                    (self.data['country'] == country) & 
                    (self.data['series_kind'] == series)
                ]
                
                if len(subset) > 12:  # Need at least a year of data
                    # Calculate monthly average as % of annual average
                    annual_avg = subset['value_native'].mean()
                    monthly_coeffs = subset.groupby('month')['value_native'].mean() / annual_avg
                    seasonal_coeffs[country][series] = monthly_coeffs.to_dict()
        
        seasonality['seasonal_coefficients'] = seasonal_coeffs
        
        return seasonality
    
    def identify_outliers(self, method: str = 'iqr', threshold: float = 1.5) -> Dict[str, pd.DataFrame]:
        """
        Identify outliers in the data.
        
        Args:
            method: Method for outlier detection ('iqr' or 'zscore')
            threshold: Threshold for outlier detection
            
        Returns:
            Dict with outlier analysis results
        """
        outliers = {}
        
        for country in self.data['country'].unique():
            outliers[country] = {}
            for series in self.data['series_kind'].unique():
                subset = self.data[
                    (self.data['country'] == country) & 
                    (self.data['series_kind'] == series)
                ].copy()
                
                if len(subset) < 4:  # Need minimum data
                    continue
                
                # Identify outliers for different metrics
                metrics = ['value_native', 'mom_pct', 'yoy_pct']
                outlier_flags = {}
                
                for metric in metrics:
                    if subset[metric].isna().all():
                        continue
                        
                    if method == 'iqr':
                        Q1 = subset[metric].quantile(0.25)
                        Q3 = subset[metric].quantile(0.75)
                        IQR = Q3 - Q1
                        lower_bound = Q1 - threshold * IQR
                        upper_bound = Q3 + threshold * IQR
                        outlier_flags[f'{metric}_outlier'] = (
                            (subset[metric] < lower_bound) | 
                            (subset[metric] > upper_bound)
                        )
                    elif method == 'zscore':
                        z_scores = np.abs((subset[metric] - subset[metric].mean()) / subset[metric].std())
                        outlier_flags[f'{metric}_outlier'] = z_scores > threshold
                
                # Combine outlier flags
                for flag_col, flag_values in outlier_flags.items():
                    subset[flag_col] = flag_values
                
                # Get outlier records
                outlier_cols = [col for col in subset.columns if col.endswith('_outlier')]
                if outlier_cols:
                    outlier_mask = subset[outlier_cols].any(axis=1)
                    outlier_records = subset[outlier_mask].copy()
                    
                    if len(outlier_records) > 0:
                        outliers[country][series] = outlier_records[
                            ['period', 'period_str', 'value_native', 'mom_pct', 'yoy_pct'] + outlier_cols
                        ]
        
        return outliers
    
    def correlation_analysis(self) -> Dict[str, Any]:
        """
        Analyze correlations between UK and US series.
        
        Returns:
            Dict with correlation analysis results
        """
        correlations = {}
        
        # Prepare data for correlation analysis
        uk_data = self.data[self.data['country'] == 'UK'].set_index(['period', 'series_kind'])
        us_data = self.data[self.data['country'] == 'US'].set_index(['period', 'series_kind'])
        
        # Calculate correlations for each series pair
        uk_series = uk_data.index.get_level_values('series_kind').unique()
        us_series = us_data.index.get_level_values('series_kind').unique()
        
        for uk_s in uk_series:
            correlations[uk_s] = {}
            uk_subset = uk_data.loc[uk_data.index.get_level_values('series_kind') == uk_s]
            
            for us_s in us_series:
                us_subset = us_data.loc[us_data.index.get_level_values('series_kind') == us_s]
                
                # Find common periods
                common_periods = uk_subset.index.get_level_values('period').intersection(
                    us_subset.index.get_level_values('period')
                )
                
                if len(common_periods) > 3:  # Need minimum overlap
                    uk_values = uk_subset.loc[
                        uk_subset.index.get_level_values('period').isin(common_periods)
                    ]
                    us_values = us_subset.loc[
                        us_subset.index.get_level_values('period').isin(common_periods)
                    ]
                    
                    # Calculate correlations for different metrics
                    correlations[uk_s][us_s] = {
                        'value_native': uk_values['value_native'].corr(us_values['value_native']),
                        'mom_pct': uk_values['mom_pct'].corr(us_values['mom_pct']),
                        'yoy_pct': uk_values['yoy_pct'].corr(us_values['yoy_pct']),
                        'common_periods': len(common_periods),
                        'period_range': f"{common_periods.min().strftime('%Y-%m')} to {common_periods.max().strftime('%Y-%m')}"
                    }
        
        return correlations


def analyze_retail_data(data_path: str) -> Dict[str, Any]:
    """
    Run comprehensive analysis on retail data.
    
    Args:
        data_path: Path to harmonized parquet file
        
    Returns:
        Dict with all analysis results
    """
    logger.info(f"Loading data from {data_path}")
    data = pd.read_parquet(data_path)
    
    analyzer = RetailDataAnalyzer(data)
    
    results = {
        'summary': analyzer.get_data_summary(),
        'descriptive_stats': analyzer.get_descriptive_statistics(),
        'trends': analyzer.analyze_trends(),
        'seasonality': analyzer.analyze_seasonality(),
        'outliers': analyzer.identify_outliers(),
        'correlations': analyzer.correlation_analysis()
    }
    
    logger.info("Analysis completed successfully")
    return results