"""
Advanced correlation analysis between UK and US retail patterns.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
import logging
from scipy import stats
from scipy.stats import pearsonr, spearmanr, kendalltau
from statsmodels.tsa.stattools import ccf, grangercausalitytests
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)


class RetailCorrelationAnalyzer:
    """
    Advanced correlation analysis for UK vs US retail patterns.
    """
    
    def __init__(self, data: pd.DataFrame):
        """
        Initialize correlation analyzer with retail data.
        
        Args:
            data: Harmonized retail data DataFrame
        """
        self.data = data.copy()
        self.data['period'] = pd.to_datetime(self.data['period'])
        self.data = self.data.sort_values(['country', 'series_kind', 'period'])
        
        # Prepare data for analysis
        self._prepare_correlation_data()
        
    def _prepare_correlation_data(self):
        """Prepare data structures for correlation analysis."""
        # Create separate dataframes for each country
        self.uk_data = self.data[self.data['country'] == 'UK'].set_index('period')
        self.us_data = self.data[self.data['country'] == 'US'].set_index('period')
        
        # Find common time periods
        self.common_periods = self.uk_data.index.intersection(self.us_data.index)
        logger.info(f"Common periods for analysis: {len(self.common_periods)} months")
        
        # Create aligned datasets for direct comparison
        if len(self.common_periods) > 0:
            self.uk_aligned = self.uk_data.loc[self.common_periods]
            self.us_aligned = self.us_data.loc[self.common_periods]
        else:
            self.uk_aligned = pd.DataFrame()
            self.us_aligned = pd.DataFrame()
    
    def compute_basic_correlations(self) -> Dict[str, Any]:
        """
        Compute basic correlation coefficients between UK and US patterns.
        
        Returns:
            Dict with correlation analysis results
        """
        correlations = {
            'pearson': {},
            'spearman': {},
            'kendall': {},
            'summary': {}
        }
        
        if len(self.common_periods) < 3:
            logger.warning("Insufficient common periods for correlation analysis")
            return correlations
        
        # Metrics to analyze
        metrics = ['value_native', 'mom_pct', 'yoy_pct', 'rolling_3m', 'rolling_6m', 'rolling_12m']
        
        # Analyze correlations for each available combination
        for uk_series in self.uk_data['series_kind'].unique():
            uk_subset = self.uk_aligned[self.uk_aligned['series_kind'] == uk_series]
            
            for us_series in self.us_data['series_kind'].unique():
                us_subset = self.us_aligned[self.us_aligned['series_kind'] == us_series]
                
                comparison_key = f"{uk_series}(UK)_vs_{us_series}(US)"
                correlations['pearson'][comparison_key] = {}
                correlations['spearman'][comparison_key] = {}
                correlations['kendall'][comparison_key] = {}
                
                for metric in metrics:
                    if metric in uk_subset.columns and metric in us_subset.columns:
                        uk_values = uk_subset[metric].dropna()
                        us_values = us_subset[metric].dropna()
                        
                        # Align the series by common indices
                        common_idx = uk_values.index.intersection(us_values.index)
                        if len(common_idx) >= 3:
                            uk_aligned_values = uk_values.loc[common_idx]
                            us_aligned_values = us_values.loc[common_idx]
                            
                            # Compute different correlation types
                            try:
                                # Pearson correlation
                                pearson_r, pearson_p = pearsonr(uk_aligned_values, us_aligned_values)
                                correlations['pearson'][comparison_key][metric] = {
                                    'correlation': pearson_r,
                                    'p_value': pearson_p,
                                    'n_obs': len(uk_aligned_values)
                                }
                                
                                # Spearman correlation (rank-based)
                                spearman_r, spearman_p = spearmanr(uk_aligned_values, us_aligned_values)
                                correlations['spearman'][comparison_key][metric] = {
                                    'correlation': spearman_r,
                                    'p_value': spearman_p,
                                    'n_obs': len(uk_aligned_values)
                                }
                                
                                # Kendall correlation (tau)
                                kendall_tau, kendall_p = kendalltau(uk_aligned_values, us_aligned_values)
                                correlations['kendall'][comparison_key][metric] = {
                                    'correlation': kendall_tau,
                                    'p_value': kendall_p,
                                    'n_obs': len(uk_aligned_values)
                                }
                                
                            except Exception as e:
                                logger.warning(f"Failed to compute correlations for {comparison_key} {metric}: {str(e)}")
        
        # Generate summary statistics
        correlations['summary'] = self._summarize_correlations(correlations)
        return correlations
    
    def _summarize_correlations(self, correlations: Dict[str, Any]) -> Dict[str, Any]:
        """Summarize correlation results."""
        summary = {
            'strongest_correlations': [],
            'significant_correlations': [],
            'correlation_ranges': {}
        }
        
        all_correlations = []
        
        for method in ['pearson', 'spearman', 'kendall']:
            method_correlations = []
            
            for comparison, metrics in correlations[method].items():
                for metric, results in metrics.items():
                    corr_val = results['correlation']
                    p_val = results['p_value']
                    
                    all_correlations.append(abs(corr_val))
                    method_correlations.append(abs(corr_val))
                    
                    # Strong correlations (|r| > 0.7)
                    if abs(corr_val) > 0.7 and p_val < 0.05:
                        summary['strongest_correlations'].append({
                            'comparison': comparison,
                            'metric': metric,
                            'method': method,
                            'correlation': corr_val,
                            'p_value': p_val
                        })
                    
                    # Significant correlations (p < 0.05)
                    if p_val < 0.05:
                        summary['significant_correlations'].append({
                            'comparison': comparison,
                            'metric': metric,
                            'method': method,
                            'correlation': corr_val,
                            'p_value': p_val
                        })
            
            if method_correlations:
                summary['correlation_ranges'][method] = {
                    'min': min(method_correlations),
                    'max': max(method_correlations),
                    'mean': np.mean(method_correlations),
                    'median': np.median(method_correlations)
                }
        
        return summary
    
    def compute_temporal_correlations(self, max_lag: int = 6) -> Dict[str, Any]:
        """
        Compute cross-correlation functions to identify lead-lag relationships.
        
        Args:
            max_lag: Maximum lag to test (in months)
            
        Returns:
            Dict with temporal correlation analysis
        """
        temporal_correlations = {
            'cross_correlations': {},
            'optimal_lags': {},
            'lead_lag_analysis': {}
        }
        
        if len(self.common_periods) < max_lag + 3:
            logger.warning(f"Insufficient data for temporal correlation analysis (need >{max_lag + 3} periods)")
            return temporal_correlations
        
        metrics = ['value_native', 'mom_pct', 'yoy_pct']
        
        for uk_series in self.uk_data['series_kind'].unique():
            uk_subset = self.uk_aligned[self.uk_aligned['series_kind'] == uk_series]
            
            for us_series in self.us_data['series_kind'].unique():
                us_subset = self.us_aligned[self.us_aligned['series_kind'] == us_series]
                
                comparison_key = f"{uk_series}(UK)_vs_{us_series}(US)"
                temporal_correlations['cross_correlations'][comparison_key] = {}
                temporal_correlations['optimal_lags'][comparison_key] = {}
                
                for metric in metrics:
                    if metric in uk_subset.columns and metric in us_subset.columns:
                        uk_values = uk_subset[metric].dropna()
                        us_values = us_subset[metric].dropna()
                        
                        # Align series
                        common_idx = uk_values.index.intersection(us_values.index)
                        if len(common_idx) >= max_lag + 3:
                            uk_series_vals = uk_values.loc[common_idx].values
                            us_series_vals = us_values.loc[common_idx].values
                            
                            try:
                                # Compute cross-correlation function
                                cross_corr = ccf(uk_series_vals, us_series_vals, adjusted=False)
                                
                                # Get correlations for different lags
                                lags = np.arange(-max_lag, max_lag + 1)
                                ccf_values = cross_corr[:len(lags)]
                                
                                # Find optimal lag
                                max_ccf_idx = np.argmax(np.abs(ccf_values))
                                optimal_lag = lags[max_ccf_idx]
                                optimal_correlation = ccf_values[max_ccf_idx]
                                
                                temporal_correlations['cross_correlations'][comparison_key][metric] = {
                                    'lags': lags.tolist(),
                                    'correlations': ccf_values.tolist(),
                                    'optimal_lag': optimal_lag,
                                    'optimal_correlation': optimal_correlation
                                }
                                
                                temporal_correlations['optimal_lags'][comparison_key][metric] = {
                                    'lag': optimal_lag,
                                    'correlation': optimal_correlation,
                                    'interpretation': self._interpret_lag(optimal_lag, optimal_correlation)
                                }
                                
                            except Exception as e:
                                logger.warning(f"Failed to compute cross-correlation for {comparison_key} {metric}: {str(e)}")
        
        # Analyze lead-lag patterns
        temporal_correlations['lead_lag_analysis'] = self._analyze_lead_lag_patterns(temporal_correlations)
        return temporal_correlations
    
    def _interpret_lag(self, lag: int, correlation: float) -> str:
        """Interpret lag results."""
        if abs(correlation) < 0.3:
            return "Weak correlation - no clear lead-lag relationship"
        
        if lag == 0:
            return f"Synchronous relationship (r={correlation:.3f})"
        elif lag > 0:
            return f"US leads UK by {lag} month(s) (r={correlation:.3f})"
        else:
            return f"UK leads US by {abs(lag)} month(s) (r={correlation:.3f})"
    
    def _analyze_lead_lag_patterns(self, temporal_correlations: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze patterns in lead-lag relationships."""
        analysis = {
            'synchronous_relationships': [],
            'uk_leading_patterns': [],
            'us_leading_patterns': [],
            'summary_statistics': {}
        }
        
        all_lags = []
        significant_relationships = []
        
        for comparison, metrics in temporal_correlations['optimal_lags'].items():
            for metric, lag_data in metrics.items():
                lag = lag_data['lag']
                correlation = lag_data['correlation']
                
                all_lags.append(lag)
                
                if abs(correlation) >= 0.3:  # Threshold for meaningful correlation
                    significant_relationships.append({
                        'comparison': comparison,
                        'metric': metric,
                        'lag': lag,
                        'correlation': correlation
                    })
                    
                    if lag == 0:
                        analysis['synchronous_relationships'].append({
                            'comparison': comparison,
                            'metric': metric,
                            'correlation': correlation
                        })
                    elif lag > 0:
                        analysis['us_leading_patterns'].append({
                            'comparison': comparison,
                            'metric': metric,
                            'lag': lag,
                            'correlation': correlation
                        })
                    else:
                        analysis['uk_leading_patterns'].append({
                            'comparison': comparison,
                            'metric': metric,
                            'lag': abs(lag),
                            'correlation': correlation
                        })
        
        if all_lags:
            analysis['summary_statistics'] = {
                'mean_lag': np.mean(all_lags),
                'median_lag': np.median(all_lags),
                'dominant_pattern': self._determine_dominant_pattern(all_lags),
                'significant_relationships_count': len(significant_relationships)
            }
        
        return analysis
    
    def _determine_dominant_pattern(self, lags: List[int]) -> str:
        """Determine the dominant lead-lag pattern."""
        positive_lags = [lag for lag in lags if lag > 0]
        negative_lags = [lag for lag in lags if lag < 0]
        zero_lags = [lag for lag in lags if lag == 0]
        
        if len(zero_lags) >= len(positive_lags) and len(zero_lags) >= len(negative_lags):
            return "Synchronous"
        elif len(positive_lags) > len(negative_lags):
            return "US Leading"
        else:
            return "UK Leading"
    
    def compute_rolling_correlations(self, window: int = 12) -> Dict[str, Any]:
        """
        Compute rolling correlations to identify time-varying relationships.
        
        Args:
            window: Rolling window size in months
            
        Returns:
            Dict with rolling correlation analysis
        """
        rolling_correlations = {
            'time_series': {},
            'correlation_stability': {},
            'trend_analysis': {}
        }
        
        if len(self.common_periods) < window + 3:
            logger.warning(f"Insufficient data for rolling correlation analysis (need >{window + 3} periods)")
            return rolling_correlations
        
        metrics = ['value_native', 'mom_pct', 'yoy_pct']
        
        for uk_series in self.uk_data['series_kind'].unique():
            uk_subset = self.uk_aligned[self.uk_aligned['series_kind'] == uk_series]
            
            for us_series in self.us_data['series_kind'].unique():
                us_subset = self.us_aligned[self.us_aligned['series_kind'] == us_series]
                
                comparison_key = f"{uk_series}(UK)_vs_{us_series}(US)"
                rolling_correlations['time_series'][comparison_key] = {}
                
                for metric in metrics:
                    if metric in uk_subset.columns and metric in us_subset.columns:
                        uk_values = uk_subset[metric].dropna()
                        us_values = us_subset[metric].dropna()
                        
                        # Align series
                        common_idx = uk_values.index.intersection(us_values.index)
                        if len(common_idx) >= window + 3:
                            uk_series_vals = uk_values.loc[common_idx]
                            us_series_vals = us_values.loc[common_idx]
                            
                            # Compute rolling correlation
                            rolling_corr = uk_series_vals.rolling(window).corr(us_series_vals)
                            rolling_corr = rolling_corr.dropna()
                            
                            if len(rolling_corr) > 0:
                                rolling_correlations['time_series'][comparison_key][metric] = {
                                    'dates': rolling_corr.index.strftime('%Y-%m').tolist(),
                                    'correlations': rolling_corr.values.tolist(),
                                    'mean_correlation': rolling_corr.mean(),
                                    'correlation_std': rolling_corr.std(),
                                    'min_correlation': rolling_corr.min(),
                                    'max_correlation': rolling_corr.max()
                                }
                                
                                # Analyze correlation stability
                                stability_analysis = self._analyze_correlation_stability(rolling_corr)
                                rolling_correlations['correlation_stability'][f"{comparison_key}_{metric}"] = stability_analysis
        
        return rolling_correlations
    
    def _analyze_correlation_stability(self, rolling_corr: pd.Series) -> Dict[str, Any]:
        """Analyze the stability of rolling correlations."""
        return {
            'coefficient_of_variation': rolling_corr.std() / abs(rolling_corr.mean()) if rolling_corr.mean() != 0 else float('inf'),
            'range': rolling_corr.max() - rolling_corr.min(),
            'trend': 'increasing' if rolling_corr.iloc[-1] > rolling_corr.iloc[0] else 'decreasing',
            'stability_score': 1 / (1 + rolling_corr.std()) if rolling_corr.std() > 0 else 1,
            'periods_analyzed': len(rolling_corr)
        }
    
    def compute_sector_correlation_insights(self) -> Dict[str, Any]:
        """
        Analyze correlation patterns specific to retail sectors/metrics.
        
        Returns:
            Dict with sector-specific insights
        """
        sector_insights = {
            'metric_comparisons': {},
            'economic_implications': {},
            'forecasting_insights': {}
        }
        
        # Analyze different metric relationships
        metric_relationships = {
            'volume_vs_value': 'Relationship between physical volume and monetary value',
            'growth_synchronization': 'Synchronization of growth patterns',
            'volatility_patterns': 'Comparative volatility analysis'
        }
        
        # Compare available UK and US metrics
        uk_series = self.uk_data['series_kind'].unique()
        us_series = self.us_data['series_kind'].unique()
        
        sector_insights['metric_comparisons'] = {
            'available_uk_metrics': uk_series.tolist(),
            'available_us_metrics': us_series.tolist(),
            'comparison_feasibility': self._assess_comparison_feasibility(uk_series, us_series)
        }
        
        # Economic interpretation
        if 'volume_index' in uk_series and 'sales_value' in us_series:
            sector_insights['economic_implications'] = {
                'relationship_type': 'Volume-Value Proxy Relationship',
                'interpretation': 'UK volume index represents physical retail activity while US sales value represents monetary retail activity',
                'correlation_meaning': 'Strong correlation would suggest synchronized retail demand patterns',
                'limitations': 'Different measurement units may affect direct comparability'
            }
        
        # Forecasting insights
        basic_corr = self.compute_basic_correlations()
        significant_correlations = basic_corr['summary'].get('significant_correlations', [])
        
        if significant_correlations:
            sector_insights['forecasting_insights'] = {
                'cross_country_predictability': 'Significant correlations detected - potential for cross-country forecasting',
                'recommended_approach': 'Consider multivariate models incorporating both UK and US patterns',
                'strongest_relationships': [
                    {
                        'relationship': item['comparison'] + '_' + item['metric'],
                        'correlation': item['correlation'],
                        'method': item['method']
                    }
                    for item in significant_correlations[:3]  # Top 3
                ]
            }
        else:
            sector_insights['forecasting_insights'] = {
                'cross_country_predictability': 'Limited correlation detected - independent forecasting recommended',
                'recommended_approach': 'Develop separate models for UK and US with market-specific factors'
            }
        
        return sector_insights
    
    def _assess_comparison_feasibility(self, uk_series: np.ndarray, us_series: np.ndarray) -> Dict[str, Any]:
        """Assess feasibility of cross-country comparisons."""
        feasibility = {
            'direct_comparisons': [],
            'proxy_comparisons': [],
            'limitations': []
        }
        
        # Direct comparisons (same metric types)
        common_series = set(uk_series).intersection(set(us_series))
        if common_series:
            feasibility['direct_comparisons'] = list(common_series)
        
        # Proxy comparisons (related but different metrics)
        proxy_mapping = {
            ('volume_index', 'sales_value'): 'Volume-to-Value proxy relationship',
            ('sales_value', 'volume_index'): 'Value-to-Volume proxy relationship'
        }
        
        for uk_s in uk_series:
            for us_s in us_series:
                if (uk_s, us_s) in proxy_mapping:
                    feasibility['proxy_comparisons'].append({
                        'uk_metric': uk_s,
                        'us_metric': us_s,
                        'relationship_type': proxy_mapping[(uk_s, us_s)]
                    })
        
        # Limitations
        if len(feasibility['direct_comparisons']) == 0:
            feasibility['limitations'].append('No directly comparable metrics available')
        
        if len(self.common_periods) < 12:
            feasibility['limitations'].append('Limited temporal overlap for robust correlation analysis')
        
        return feasibility


def comprehensive_correlation_analysis(data_path: str, output_dir: str) -> Dict[str, Any]:
    """
    Run comprehensive correlation analysis between UK and US retail patterns.
    
    Args:
        data_path: Path to harmonized data
        output_dir: Directory to save results
        
    Returns:
        Dict with complete correlation analysis results
    """
    logger.info("Starting comprehensive correlation analysis")
    
    # Load data
    data = pd.read_parquet(data_path)
    analyzer = RetailCorrelationAnalyzer(data)
    
    # Run all correlation analyses
    results = {
        'basic_correlations': analyzer.compute_basic_correlations(),
        'temporal_correlations': analyzer.compute_temporal_correlations(max_lag=6),
        'rolling_correlations': analyzer.compute_rolling_correlations(window=6),
        'sector_insights': analyzer.compute_sector_correlation_insights(),
        'data_summary': {
            'total_records': len(data),
            'common_periods': len(analyzer.common_periods),
            'uk_date_range': f"{analyzer.uk_data.index.min().strftime('%Y-%m')} to {analyzer.uk_data.index.max().strftime('%Y-%m')}",
            'us_date_range': f"{analyzer.us_data.index.min().strftime('%Y-%m')} to {analyzer.us_data.index.max().strftime('%Y-%m')}",
            'overlap_periods': analyzer.common_periods.strftime('%Y-%m').tolist()
        }
    }
    
    logger.info("Comprehensive correlation analysis completed")
    return results