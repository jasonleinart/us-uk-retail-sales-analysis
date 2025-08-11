"""
Advanced outlier detection and handling for retail data modeling.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
import logging
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from scipy import stats
import warnings

logger = logging.getLogger(__name__)


class RetailOutlierDetector:
    """
    Advanced outlier detection and handling for retail time series data.
    """
    
    def __init__(self, data: pd.DataFrame):
        """
        Initialize outlier detector with retail data.
        
        Args:
            data: Harmonized retail data DataFrame
        """
        self.data = data.copy()
        self.data['period'] = pd.to_datetime(self.data['period'])
        self.outlier_results = {}
        self.treatment_log = []
        
    def detect_outliers_multiple_methods(self, methods: List[str] = None) -> Dict[str, Any]:
        """
        Apply multiple outlier detection methods and combine results.
        
        Args:
            methods: List of methods to use ['iqr', 'zscore', 'isolation_forest', 'seasonal']
            
        Returns:
            Dict with outlier detection results by method
        """
        if methods is None:
            methods = ['iqr', 'zscore', 'isolation_forest', 'seasonal']
        
        all_results = {}
        
        for country in self.data['country'].unique():
            all_results[country] = {}
            for series in self.data['series_kind'].unique():
                subset = self.data[
                    (self.data['country'] == country) & 
                    (self.data['series_kind'] == series)
                ].copy().sort_values('period')
                
                if len(subset) < 4:  # Need minimum data
                    continue
                    
                all_results[country][series] = {}
                
                # Apply each method
                for method in methods:
                    try:
                        if method == 'iqr':
                            outliers = self._detect_iqr_outliers(subset)
                        elif method == 'zscore':
                            outliers = self._detect_zscore_outliers(subset)
                        elif method == 'isolation_forest':
                            outliers = self._detect_isolation_forest_outliers(subset)
                        elif method == 'seasonal':
                            outliers = self._detect_seasonal_outliers(subset)
                        else:
                            continue
                            
                        all_results[country][series][method] = outliers
                        
                    except Exception as e:
                        logger.warning(f"Failed to apply {method} method for {country} {series}: {str(e)}")
                        all_results[country][series][method] = pd.DataFrame()
        
        self.outlier_results = all_results
        return all_results
    
    def _detect_iqr_outliers(self, data: pd.DataFrame, threshold: float = 1.5) -> pd.DataFrame:
        """Detect outliers using Interquartile Range method."""
        outliers = data.copy()
        outlier_flags = pd.DataFrame(index=data.index)
        
        metrics = ['value_native', 'mom_pct', 'yoy_pct']
        
        for metric in metrics:
            if data[metric].isna().all() or data[metric].nunique() < 2:
                continue
                
            Q1 = data[metric].quantile(0.25)
            Q3 = data[metric].quantile(0.75)
            IQR = Q3 - Q1
            
            if IQR == 0:  # No variability
                continue
                
            lower_bound = Q1 - threshold * IQR
            upper_bound = Q3 + threshold * IQR
            
            outlier_mask = (data[metric] < lower_bound) | (data[metric] > upper_bound)
            outlier_flags[f'{metric}_iqr_outlier'] = outlier_mask
        
        # Combine with outlier flags
        for col in outlier_flags.columns:
            outliers[col] = outlier_flags[col]
        
        # Return only outlier records
        outlier_cols = [col for col in outliers.columns if col.endswith('_outlier')]
        if outlier_cols:
            outlier_mask = outliers[outlier_cols].any(axis=1)
            return outliers[outlier_mask]
        
        return pd.DataFrame()
    
    def _detect_zscore_outliers(self, data: pd.DataFrame, threshold: float = 2.5) -> pd.DataFrame:
        """Detect outliers using Z-Score method."""
        outliers = data.copy()
        outlier_flags = pd.DataFrame(index=data.index)
        
        metrics = ['value_native', 'mom_pct', 'yoy_pct']
        
        for metric in metrics:
            if data[metric].isna().all() or data[metric].std() == 0:
                continue
                
            z_scores = np.abs((data[metric] - data[metric].mean()) / data[metric].std())
            outlier_mask = z_scores > threshold
            outlier_flags[f'{metric}_zscore_outlier'] = outlier_mask
            outliers[f'{metric}_zscore'] = z_scores
        
        # Combine with outlier flags
        for col in outlier_flags.columns:
            outliers[col] = outlier_flags[col]
        
        # Return only outlier records
        outlier_cols = [col for col in outliers.columns if col.endswith('_outlier')]
        if outlier_cols:
            outlier_mask = outliers[outlier_cols].any(axis=1)
            return outliers[outlier_mask]
        
        return pd.DataFrame()
    
    def _detect_isolation_forest_outliers(self, data: pd.DataFrame, contamination: float = 0.1) -> pd.DataFrame:
        """Detect outliers using Isolation Forest."""
        # Prepare features for multivariate outlier detection
        feature_cols = ['value_native', 'mom_pct', 'yoy_pct', 'rolling_3m', 'rolling_6m']
        features = data[feature_cols].select_dtypes(include=[np.number])
        
        # Remove columns with all NaN or constant values
        features = features.loc[:, features.notna().any() & (features.nunique() > 1)]
        
        if features.shape[1] < 2 or features.shape[0] < 4:
            return pd.DataFrame()
        
        # Fill NaN values with median
        features_filled = features.fillna(features.median())
        
        # Standardize features
        scaler = StandardScaler()
        features_scaled = scaler.fit_transform(features_filled)
        
        # Apply Isolation Forest
        iso_forest = IsolationForest(
            contamination=contamination,
            random_state=42,
            n_estimators=100
        )
        
        outlier_predictions = iso_forest.fit_predict(features_scaled)
        anomaly_scores = iso_forest.decision_function(features_scaled)
        
        # Create result DataFrame
        outliers = data.copy()
        outliers['isolation_forest_outlier'] = outlier_predictions == -1
        outliers['anomaly_score'] = anomaly_scores
        
        # Return only outlier records
        if outliers['isolation_forest_outlier'].any():
            return outliers[outliers['isolation_forest_outlier']]
        
        return pd.DataFrame()
    
    def _detect_seasonal_outliers(self, data: pd.DataFrame, threshold: float = 2.0) -> pd.DataFrame:
        """Detect seasonal outliers using seasonal decomposition residuals."""
        if len(data) < 12:  # Need at least a year of data
            return pd.DataFrame()
        
        # Extract month and calculate seasonal baseline
        data_copy = data.copy()
        data_copy['month'] = data_copy['period'].dt.month
        
        outliers = pd.DataFrame()
        
        for metric in ['value_native', 'mom_pct']:
            if data_copy[metric].isna().all():
                continue
            
            # Calculate monthly averages as seasonal baseline
            monthly_avg = data_copy.groupby('month')[metric].mean()
            monthly_std = data_copy.groupby('month')[metric].std()
            
            # For each observation, compare to its seasonal baseline
            seasonal_residuals = []
            seasonal_outlier_flags = []
            
            for _, row in data_copy.iterrows():
                month = row['month']
                value = row[metric]
                
                if pd.isna(value):
                    seasonal_residuals.append(np.nan)
                    seasonal_outlier_flags.append(False)
                    continue
                
                expected = monthly_avg[month]
                std_dev = monthly_std[month] if not pd.isna(monthly_std[month]) else data_copy[metric].std()
                
                if std_dev == 0 or pd.isna(std_dev):
                    residual = 0
                    is_outlier = False
                else:
                    residual = abs(value - expected) / std_dev
                    is_outlier = residual > threshold
                
                seasonal_residuals.append(residual)
                seasonal_outlier_flags.append(is_outlier)
            
            data_copy[f'{metric}_seasonal_residual'] = seasonal_residuals
            data_copy[f'{metric}_seasonal_outlier'] = seasonal_outlier_flags
        
        # Return records flagged as seasonal outliers
        seasonal_cols = [col for col in data_copy.columns if col.endswith('_seasonal_outlier')]
        if seasonal_cols:
            outlier_mask = data_copy[seasonal_cols].any(axis=1)
            if outlier_mask.any():
                return data_copy[outlier_mask]
        
        return pd.DataFrame()
    
    def consensus_outlier_detection(self, min_methods: int = 2) -> pd.DataFrame:
        """
        Create consensus outlier detection requiring agreement from multiple methods.
        
        Args:
            min_methods: Minimum number of methods that must agree to flag as outlier
            
        Returns:
            DataFrame with consensus outliers
        """
        if not self.outlier_results:
            self.detect_outliers_multiple_methods()
        
        consensus_outliers = []
        
        for country in self.outlier_results:
            for series in self.outlier_results[country]:
                # Collect all outlier records from different methods
                method_outliers = {}
                
                for method, outliers_df in self.outlier_results[country][series].items():
                    if len(outliers_df) > 0:
                        # Group by period
                        for period in outliers_df['period'].unique():
                            period_str = pd.to_datetime(period).strftime('%Y-%m')
                            
                            if period_str not in method_outliers:
                                method_outliers[period_str] = {'methods': [], 'data': None}
                            
                            method_outliers[period_str]['methods'].append(method)
                            if method_outliers[period_str]['data'] is None:
                                method_outliers[period_str]['data'] = outliers_df[
                                    outliers_df['period'] == period
                                ].iloc[0]
                
                # Filter by consensus requirement
                for period_str, info in method_outliers.items():
                    if len(info['methods']) >= min_methods:
                        outlier_record = info['data'].copy()
                        outlier_record['consensus_methods'] = ', '.join(info['methods'])
                        outlier_record['method_count'] = len(info['methods'])
                        outlier_record['country'] = country
                        outlier_record['series_kind'] = series
                        consensus_outliers.append(outlier_record)
        
        if consensus_outliers:
            return pd.DataFrame(consensus_outliers)
        else:
            return pd.DataFrame()
    
    def analyze_outlier_impact(self, outliers_df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze the potential impact of outliers on model training.
        
        Args:
            outliers_df: DataFrame with detected outliers
            
        Returns:
            Dict with impact analysis
        """
        impact_analysis = {
            'summary': {},
            'by_country_series': {},
            'temporal_analysis': {},
            'magnitude_analysis': {}
        }
        
        if len(outliers_df) == 0:
            impact_analysis['summary'] = {'total_outliers': 0, 'impact_assessment': 'No outliers detected'}
            return impact_analysis
        
        # Summary statistics
        impact_analysis['summary'] = {
            'total_outliers': len(outliers_df),
            'countries_affected': outliers_df['country'].nunique(),
            'series_affected': outliers_df['series_kind'].nunique(),
            'date_range': f"{outliers_df['period'].min().strftime('%Y-%m')} to {outliers_df['period'].max().strftime('%Y-%m')}"
        }
        
        # Analysis by country and series
        for country in outliers_df['country'].unique():
            impact_analysis['by_country_series'][country] = {}
            country_data = outliers_df[outliers_df['country'] == country]
            
            for series in country_data['series_kind'].unique():
                series_data = country_data[country_data['series_kind'] == series]
                
                # Get full series for comparison
                full_series = self.data[
                    (self.data['country'] == country) & 
                    (self.data['series_kind'] == series)
                ]
                
                impact_analysis['by_country_series'][country][series] = {
                    'outlier_count': len(series_data),
                    'outlier_percentage': len(series_data) / len(full_series) * 100,
                    'avg_deviation_mom': series_data['mom_pct'].std() if not series_data['mom_pct'].isna().all() else None,
                    'avg_deviation_yoy': series_data['yoy_pct'].std() if not series_data['yoy_pct'].isna().all() else None,
                    'periods_affected': series_data['period'].dt.strftime('%Y-%m').tolist()
                }
        
        # Temporal clustering analysis
        outlier_months = outliers_df['period'].dt.to_period('M')
        month_counts = outlier_months.value_counts().sort_index()
        
        impact_analysis['temporal_analysis'] = {
            'months_with_outliers': len(month_counts),
            'max_outliers_per_month': month_counts.max(),
            'clustered_periods': month_counts[month_counts > 1].to_dict()
        }
        
        # Magnitude analysis
        if not outliers_df['mom_pct'].isna().all():
            mom_outliers = outliers_df['mom_pct'].dropna()
            impact_analysis['magnitude_analysis']['mom_pct'] = {
                'mean_magnitude': abs(mom_outliers).mean(),
                'max_magnitude': abs(mom_outliers).max(),
                'extreme_outliers': len(mom_outliers[abs(mom_outliers) > 0.01])  # >1% MoM change
            }
        
        if not outliers_df['yoy_pct'].isna().all():
            yoy_outliers = outliers_df['yoy_pct'].dropna()
            impact_analysis['magnitude_analysis']['yoy_pct'] = {
                'mean_magnitude': abs(yoy_outliers).mean(),
                'max_magnitude': abs(yoy_outliers).max(),
                'extreme_outliers': len(yoy_outliers[abs(yoy_outliers) > 0.05])  # >5% YoY change
            }
        
        # Overall impact assessment
        outlier_pct = len(outliers_df) / len(self.data) * 100
        if outlier_pct > 15:
            severity = 'HIGH'
        elif outlier_pct > 5:
            severity = 'MEDIUM'
        else:
            severity = 'LOW'
            
        impact_analysis['summary']['outlier_percentage'] = outlier_pct
        impact_analysis['summary']['impact_severity'] = severity
        
        return impact_analysis
    
    def apply_outlier_treatment(self, 
                              outliers_df: pd.DataFrame, 
                              method: str = 'winsorize',
                              **kwargs) -> pd.DataFrame:
        """
        Apply outlier treatment to the dataset.
        
        Args:
            outliers_df: DataFrame with detected outliers
            method: Treatment method ('remove', 'winsorize', 'interpolate', 'flag_only')
            **kwargs: Additional parameters for treatment methods
            
        Returns:
            Treated dataset
        """
        treated_data = self.data.copy()
        treatment_summary = {'method': method, 'records_affected': 0, 'details': []}
        
        if len(outliers_df) == 0:
            logger.info("No outliers to treat")
            return treated_data
        
        for _, outlier_row in outliers_df.iterrows():
            # Find matching record in original data
            mask = (
                (treated_data['country'] == outlier_row['country']) &
                (treated_data['series_kind'] == outlier_row['series_kind']) &
                (treated_data['period'] == outlier_row['period'])
            )
            
            matching_rows = treated_data[mask]
            if len(matching_rows) == 0:
                continue
                
            original_idx = matching_rows.index[0]
            treatment_summary['records_affected'] += 1
            
            if method == 'remove':
                # Mark for removal (will be dropped later)
                treated_data.loc[original_idx, 'outlier_removed'] = True
                treatment_summary['details'].append(f"Removed {outlier_row['country']} {outlier_row['series_kind']} {outlier_row['period'].strftime('%Y-%m')}")
                
            elif method == 'winsorize':
                # Replace with percentile values
                percentile = kwargs.get('percentile', 5)  # Default to 5th/95th percentiles
                
                for metric in ['value_native', 'mom_pct', 'yoy_pct']:
                    if metric in outlier_row and not pd.isna(outlier_row[metric]):
                        # Get series data for percentile calculation
                        series_data = self.data[
                            (self.data['country'] == outlier_row['country']) &
                            (self.data['series_kind'] == outlier_row['series_kind'])
                        ][metric].dropna()
                        
                        if len(series_data) > 2:
                            lower_bound = np.percentile(series_data, percentile)
                            upper_bound = np.percentile(series_data, 100 - percentile)
                            
                            original_value = treated_data.loc[original_idx, metric]
                            if original_value < lower_bound:
                                treated_data.loc[original_idx, metric] = lower_bound
                                treatment_summary['details'].append(f"Winsorized {metric} to {lower_bound:.6f} for {outlier_row['country']} {outlier_row['series_kind']} {outlier_row['period'].strftime('%Y-%m')}")
                            elif original_value > upper_bound:
                                treated_data.loc[original_idx, metric] = upper_bound
                                treatment_summary['details'].append(f"Winsorized {metric} to {upper_bound:.6f} for {outlier_row['country']} {outlier_row['series_kind']} {outlier_row['period'].strftime('%Y-%m')}")
                
            elif method == 'interpolate':
                # Replace with interpolated values
                for metric in ['value_native', 'mom_pct', 'yoy_pct']:
                    if metric in outlier_row and not pd.isna(outlier_row[metric]):
                        # Get time series for interpolation
                        series_mask = (
                            (self.data['country'] == outlier_row['country']) &
                            (self.data['series_kind'] == outlier_row['series_kind'])
                        )
                        time_series = self.data[series_mask].sort_values('period').set_index('period')[metric]
                        
                        # Temporarily set outlier to NaN and interpolate
                        time_series.loc[outlier_row['period']] = np.nan
                        interpolated_series = time_series.interpolate(method='linear')
                        
                        if not pd.isna(interpolated_series.loc[outlier_row['period']]):
                            new_value = interpolated_series.loc[outlier_row['period']]
                            treated_data.loc[original_idx, metric] = new_value
                            treatment_summary['details'].append(f"Interpolated {metric} to {new_value:.6f} for {outlier_row['country']} {outlier_row['series_kind']} {outlier_row['period'].strftime('%Y-%m')}")
            
            elif method == 'flag_only':
                # Just add outlier flag without changing values
                treated_data.loc[original_idx, 'outlier_flag'] = True
                treatment_summary['details'].append(f"Flagged outlier {outlier_row['country']} {outlier_row['series_kind']} {outlier_row['period'].strftime('%Y-%m')}")
        
        # Remove records if method is 'remove'
        if method == 'remove' and 'outlier_removed' in treated_data.columns:
            treated_data = treated_data[treated_data['outlier_removed'] != True]
            treated_data = treated_data.drop('outlier_removed', axis=1)
        
        self.treatment_log.append(treatment_summary)
        logger.info(f"Applied {method} treatment to {treatment_summary['records_affected']} records")
        
        return treated_data
    
    def validate_treatment_effectiveness(self, original_data: pd.DataFrame, treated_data: pd.DataFrame) -> Dict[str, Any]:
        """
        Validate the effectiveness of outlier treatment.
        
        Args:
            original_data: Original dataset before treatment
            treated_data: Dataset after outlier treatment
            
        Returns:
            Validation results
        """
        validation_results = {
            'data_integrity': {},
            'statistical_changes': {},
            'distribution_changes': {},
            'modeling_impact': {}
        }
        
        # Data integrity checks
        validation_results['data_integrity'] = {
            'original_count': len(original_data),
            'treated_count': len(treated_data),
            'records_changed': len(original_data) - len(treated_data),
            'data_loss_percentage': (len(original_data) - len(treated_data)) / len(original_data) * 100
        }
        
        # Statistical changes
        metrics = ['value_native', 'mom_pct', 'yoy_pct']
        validation_results['statistical_changes'] = {}
        
        for metric in metrics:
            if metric in original_data.columns and metric in treated_data.columns:
                orig_values = original_data[metric].dropna()
                treat_values = treated_data[metric].dropna()
                
                if len(orig_values) > 0 and len(treat_values) > 0:
                    validation_results['statistical_changes'][metric] = {
                        'mean_change': treat_values.mean() - orig_values.mean(),
                        'std_change': treat_values.std() - orig_values.std(),
                        'outlier_reduction': len(orig_values[abs(orig_values - orig_values.mean()) > 2 * orig_values.std()]) - 
                                           len(treat_values[abs(treat_values - treat_values.mean()) > 2 * treat_values.std()])
                    }
        
        # Distribution normality improvement
        for metric in metrics:
            if metric in treated_data.columns:
                treated_values = treated_data[metric].dropna()
                if len(treated_values) > 3:
                    # Shapiro-Wilk test for normality
                    _, p_value = stats.shapiro(treated_values)
                    validation_results['distribution_changes'][f'{metric}_normality_p_value'] = p_value
        
        # Modeling impact assessment
        for country in treated_data['country'].unique():
            for series in treated_data['series_kind'].unique():
                subset = treated_data[
                    (treated_data['country'] == country) &
                    (treated_data['series_kind'] == series)
                ].sort_values('period')
                
                if len(subset) > 3:
                    # Calculate autocorrelation for time series quality
                    values = subset['value_native'].dropna()
                    if len(values) > 2:
                        autocorr = values.autocorr(lag=1) if len(values) > 1 else 0
                        validation_results['modeling_impact'][f'{country}_{series}_autocorr'] = autocorr
        
        return validation_results


def comprehensive_outlier_analysis(data_path: str, output_dir: str) -> Dict[str, Any]:
    """
    Run comprehensive outlier detection and treatment analysis.
    
    Args:
        data_path: Path to harmonized data
        output_dir: Directory to save results
        
    Returns:
        Dict with complete analysis results
    """
    logger.info("Starting comprehensive outlier analysis")
    
    # Load data
    data = pd.read_parquet(data_path)
    detector = RetailOutlierDetector(data)
    
    # Step 1: Multi-method outlier detection
    logger.info("Applying multiple outlier detection methods")
    outlier_results = detector.detect_outliers_multiple_methods()
    
    # Step 2: Consensus outlier detection
    logger.info("Creating consensus outlier detection")
    consensus_outliers = detector.consensus_outlier_detection(min_methods=2)
    
    # Step 3: Impact analysis
    logger.info("Analyzing outlier impact on modeling")
    impact_analysis = detector.analyze_outlier_impact(consensus_outliers)
    
    # Step 4: Test different treatment methods
    treatment_results = {}
    
    if len(consensus_outliers) > 0:
        # Test winsorization
        logger.info("Testing winsorization treatment")
        treated_winsorize = detector.apply_outlier_treatment(consensus_outliers, method='winsorize', percentile=5)
        winsorize_validation = detector.validate_treatment_effectiveness(data, treated_winsorize)
        treatment_results['winsorize'] = {
            'treated_data': treated_winsorize,
            'validation': winsorize_validation
        }
        
        # Test interpolation
        logger.info("Testing interpolation treatment")
        detector_interp = RetailOutlierDetector(data)  # Fresh instance
        treated_interpolate = detector_interp.apply_outlier_treatment(consensus_outliers, method='interpolate')
        interpolate_validation = detector_interp.validate_treatment_effectiveness(data, treated_interpolate)
        treatment_results['interpolate'] = {
            'treated_data': treated_interpolate,
            'validation': interpolate_validation
        }
        
        # Test flagging only
        logger.info("Testing flag-only treatment")
        detector_flag = RetailOutlierDetector(data)  # Fresh instance
        treated_flag = detector_flag.apply_outlier_treatment(consensus_outliers, method='flag_only')
        flag_validation = detector_flag.validate_treatment_effectiveness(data, treated_flag)
        treatment_results['flag_only'] = {
            'treated_data': treated_flag,
            'validation': flag_validation
        }
    
    # Compile results
    results = {
        'original_data': data,
        'outlier_detection_results': outlier_results,
        'consensus_outliers': consensus_outliers,
        'impact_analysis': impact_analysis,
        'treatment_results': treatment_results,
        'treatment_log': detector.treatment_log,
        'recommendation': _generate_treatment_recommendation(impact_analysis, treatment_results)
    }
    
    logger.info("Comprehensive outlier analysis completed")
    return results


def _generate_treatment_recommendation(impact_analysis: Dict[str, Any], 
                                     treatment_results: Dict[str, Any]) -> Dict[str, Any]:
    """Generate treatment recommendation based on analysis results."""
    recommendation = {
        'recommended_method': 'flag_only',
        'reasoning': [],
        'alternative_methods': [],
        'model_training_notes': []
    }
    
    # Assess impact severity
    severity = impact_analysis['summary'].get('impact_severity', 'LOW')
    outlier_pct = impact_analysis['summary'].get('outlier_percentage', 0)
    
    if severity == 'HIGH' or outlier_pct > 10:
        recommendation['recommended_method'] = 'winsorize'
        recommendation['reasoning'].append("High outlier impact detected - winsorization recommended to preserve data while reducing extreme values")
    elif severity == 'MEDIUM' or outlier_pct > 3:
        recommendation['recommended_method'] = 'flag_only'
        recommendation['reasoning'].append("Medium outlier impact - flagging recommended to allow model flexibility")
    else:
        recommendation['recommended_method'] = 'flag_only'
        recommendation['reasoning'].append("Low outlier impact - minimal treatment recommended")
    
    # Additional considerations
    if len(treatment_results) > 0:
        # Check data loss in different methods
        for method, results in treatment_results.items():
            validation = results['validation']
            data_loss = validation['data_integrity'].get('data_loss_percentage', 0)
            
            if data_loss > 5:
                recommendation['reasoning'].append(f"Avoided {method} due to high data loss ({data_loss:.1f}%)")
            elif data_loss == 0 and method in ['winsorize', 'interpolate', 'flag_only']:
                recommendation['alternative_methods'].append(method)
    
    # Model training notes
    recommendation['model_training_notes'] = [
        "Consider using robust modeling techniques that handle outliers naturally",
        "Validate model performance with and without outlier treatment",
        "Monitor prediction intervals to account for outlier-related uncertainty",
        "Consider separate models for different seasonal periods if temporal clustering exists"
    ]
    
    return recommendation