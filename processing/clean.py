"""
Data Cleaning Module

Handles missing values, outliers, data quality issues, and data validation
for UK and US retail datasets.
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class RetailDataCleaner:
    """
    Cleans and validates raw retail data from UK ONS and US Census sources.
    
    Handles:
    - Missing value detection and treatment
    - Outlier detection and flagging
    - Data type validation
    - Time series gap detection
    - Data quality scoring
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize cleaner with configuration.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.outlier_threshold = config.get('processing', {}).get('outlier_threshold', 3.0)
        self.min_data_quality_score = config.get('processing', {}).get('min_quality_score', 0.8)
    
    def identify_missing_data(self, df: pd.DataFrame, dataset_name: str) -> Dict[str, Any]:
        """
        Identify missing or null values in dataset.
        
        Args:
            df: Input dataframe
            dataset_name: Name for logging (e.g., "UK", "US")
            
        Returns:
            Dictionary with missing data analysis
        """
        logger.info(f"Analyzing missing data for {dataset_name} dataset")
        
        missing_analysis = {
            'dataset': dataset_name,
            'total_rows': len(df),
            'missing_by_column': {},
            'rows_with_missing': 0,
            'quality_flags': []
        }
        
        # Check missing values by column
        for col in df.columns:
            missing_count = df[col].isna().sum()
            if missing_count > 0:
                missing_pct = (missing_count / len(df)) * 100
                missing_analysis['missing_by_column'][col] = {
                    'count': int(missing_count),
                    'percentage': round(missing_pct, 2)
                }
                
                # Flag critical missing data
                if col in ['period', 'value', 'sa_flag'] and missing_pct > 5:
                    missing_analysis['quality_flags'].append(
                        f"Critical column {col} has {missing_pct:.1f}% missing values"
                    )
        
        # Count rows with any missing values
        missing_analysis['rows_with_missing'] = int(df.isna().any(axis=1).sum())
        
        logger.info(f"{dataset_name}: {missing_analysis['rows_with_missing']}/{len(df)} rows have missing values")
        
        return missing_analysis
    
    def detect_time_series_gaps(self, df: pd.DataFrame, dataset_name: str) -> Dict[str, Any]:
        """
        Detect gaps in time series data.
        
        Args:
            df: Input dataframe with 'period' column
            dataset_name: Name for logging
            
        Returns:
            Dictionary with gap analysis
        """
        logger.info(f"Detecting time series gaps for {dataset_name} dataset")
        
        df = df.copy()
        df['period'] = pd.to_datetime(df['period'])
        
        gap_analysis = {
            'dataset': dataset_name,
            'date_range': {
                'start': df['period'].min().strftime('%Y-%m'),
                'end': df['period'].max().strftime('%Y-%m')
            },
            'expected_periods': 0,
            'actual_periods': len(df['period'].unique()),
            'missing_periods': [],
            'quality_flags': []
        }
        
        # Generate expected monthly periods
        expected_periods = pd.date_range(
            df['period'].min(), 
            df['period'].max(), 
            freq='MS'
        )
        gap_analysis['expected_periods'] = len(expected_periods)
        
        # Find missing periods
        actual_periods = set(df['period'].dt.to_period('M'))
        expected_periods_set = set(pd.to_datetime(expected_periods).to_period('M'))
        missing_periods = expected_periods_set - actual_periods
        
        if missing_periods:
            gap_analysis['missing_periods'] = [
                str(period) for period in sorted(missing_periods)
            ]
            gap_analysis['quality_flags'].append(
                f"Missing {len(missing_periods)} time periods"
            )
            logger.warning(f"{dataset_name}: Found {len(missing_periods)} missing periods")
        
        return gap_analysis
    
    def detect_outliers(self, df: pd.DataFrame, value_column: str = 'value') -> pd.DataFrame:
        """
        Detect outliers using statistical methods.
        
        Args:
            df: Input dataframe
            value_column: Column to check for outliers
            
        Returns:
            DataFrame with outlier flags added
        """
        df = df.copy()
        df['is_outlier'] = False
        df['outlier_score'] = 0.0
        
        if value_column not in df.columns:
            logger.warning(f"Value column '{value_column}' not found")
            return df
        
        # Calculate z-scores for outlier detection
        values = df[value_column].dropna()
        if len(values) > 0:
            mean_val = values.mean()
            std_val = values.std()
            
            if std_val > 0:
                z_scores = np.abs((df[value_column] - mean_val) / std_val)
                df['outlier_score'] = z_scores
                df['is_outlier'] = z_scores > self.outlier_threshold
                
                outlier_count = df['is_outlier'].sum()
                if outlier_count > 0:
                    logger.info(f"Detected {outlier_count} outliers (z-score > {self.outlier_threshold})")
        
        return df
    
    def validate_data_types(self, df: pd.DataFrame, expected_schema: Dict[str, str]) -> List[str]:
        """
        Validate data types against expected schema.
        
        Args:
            df: Input dataframe
            expected_schema: Dictionary mapping column names to expected types
            
        Returns:
            List of validation errors
        """
        validation_errors = []
        
        for col, expected_type in expected_schema.items():
            if col not in df.columns:
                validation_errors.append(f"Missing required column: {col}")
                continue
                
            actual_type = str(df[col].dtype)
            
            # Check type compatibility
            if expected_type == 'datetime' and not pd.api.types.is_datetime64_any_dtype(df[col]):
                validation_errors.append(f"Column {col} should be datetime, got {actual_type}")
            elif expected_type == 'numeric' and not pd.api.types.is_numeric_dtype(df[col]):
                validation_errors.append(f"Column {col} should be numeric, got {actual_type}")
            elif expected_type == 'string' and not pd.api.types.is_object_dtype(df[col]):
                validation_errors.append(f"Column {col} should be string, got {actual_type}")
        
        return validation_errors
    
    def handle_missing_values(self, df: pd.DataFrame, strategy: str = 'flag') -> pd.DataFrame:
        """
        Handle missing values based on strategy.
        
        Args:
            df: Input dataframe
            strategy: 'flag', 'drop', 'interpolate', or 'fill'
            
        Returns:
            DataFrame with missing values handled
        """
        df = df.copy()
        df['data_quality_issues'] = ''
        
        logger.info(f"Handling missing values using strategy: {strategy}")
        
        if strategy == 'flag':
            # Flag missing values without changing data
            missing_mask = df.isna().any(axis=1)
            df.loc[missing_mask, 'data_quality_issues'] += 'missing_values;'
            
        elif strategy == 'drop':
            # Drop rows with missing critical values
            critical_cols = ['period', 'value', 'sa_flag']
            before_count = len(df)
            df = df.dropna(subset=[col for col in critical_cols if col in df.columns])
            after_count = len(df)
            logger.info(f"Dropped {before_count - after_count} rows with missing critical values")
            
        elif strategy == 'interpolate':
            # Interpolate numeric values
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            for col in numeric_cols:
                if df[col].isna().any():
                    df[col] = df[col].interpolate(method='linear')
                    logger.info(f"Interpolated missing values in column: {col}")
                    
        elif strategy == 'fill':
            # Forward fill for categorical, interpolate for numeric
            for col in df.columns:
                if df[col].isna().any():
                    if pd.api.types.is_numeric_dtype(df[col]):
                        df[col] = df[col].interpolate(method='linear')
                    else:
                        df[col] = df[col].fillna(method='ffill')
        
        return df
    
    def calculate_data_quality_score(self, df: pd.DataFrame, missing_analysis: Dict, gap_analysis: Dict) -> float:
        """
        Calculate overall data quality score (0-1).
        
        Args:
            df: Input dataframe
            missing_analysis: Missing data analysis results
            gap_analysis: Time series gap analysis results
            
        Returns:
            Quality score between 0 and 1
        """
        score_components = []
        
        # Completeness score (based on missing values)
        missing_rows = missing_analysis.get('rows_with_missing', 0)
        completeness_score = 1.0 - (missing_rows / len(df))
        score_components.append(('completeness', completeness_score, 0.4))
        
        # Continuity score (based on time series gaps)
        expected_periods = gap_analysis.get('expected_periods', 0)
        actual_periods = gap_analysis.get('actual_periods', 0)
        if expected_periods > 0:
            continuity_score = actual_periods / expected_periods
        else:
            continuity_score = 1.0
        score_components.append(('continuity', continuity_score, 0.3))
        
        # Validity score (based on outliers and data types)
        outliers = df.get('is_outlier', pd.Series([False] * len(df))).sum()
        validity_score = 1.0 - (outliers / len(df))
        score_components.append(('validity', validity_score, 0.3))
        
        # Calculate weighted average
        total_score = sum(score * weight for _, score, weight in score_components)
        
        logger.info(f"Data quality scores: " + 
                   ", ".join([f"{name}={score:.3f}" for name, score, _ in score_components]) +
                   f", overall={total_score:.3f}")
        
        return total_score
    
    def clean_dataset(self, df: pd.DataFrame, dataset_name: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Main cleaning function that applies all cleaning steps.
        
        Args:
            df: Input dataframe
            dataset_name: Name for logging and reporting
            
        Returns:
            Tuple of (cleaned_dataframe, quality_report)
        """
        logger.info(f"Starting data cleaning for {dataset_name} dataset")
        
        # Initialize quality report
        quality_report = {
            'dataset': dataset_name,
            'original_rows': len(df),
            'cleaning_timestamp': datetime.utcnow().isoformat(),
            'steps_applied': []
        }
        
        # Step 1: Identify missing data
        missing_analysis = self.identify_missing_data(df, dataset_name)
        quality_report['missing_analysis'] = missing_analysis
        quality_report['steps_applied'].append('missing_data_analysis')
        
        # Step 2: Detect time series gaps
        gap_analysis = self.detect_time_series_gaps(df, dataset_name)
        quality_report['gap_analysis'] = gap_analysis
        quality_report['steps_applied'].append('time_series_gap_detection')
        
        # Step 3: Detect outliers
        df = self.detect_outliers(df)
        outlier_count = df['is_outlier'].sum()
        quality_report['outliers_detected'] = int(outlier_count)
        quality_report['steps_applied'].append('outlier_detection')
        
        # Step 4: Handle missing values (flag by default)
        df = self.handle_missing_values(df, strategy='flag')
        quality_report['steps_applied'].append('missing_value_handling')
        
        # Step 5: Calculate overall quality score
        quality_score = self.calculate_data_quality_score(df, missing_analysis, gap_analysis)
        quality_report['quality_score'] = round(quality_score, 3)
        quality_report['quality_grade'] = self._get_quality_grade(quality_score)
        
        # Step 6: Final validation
        quality_report['final_rows'] = len(df)
        quality_report['rows_flagged'] = int((df.get('data_quality_issues', '') != '').sum())
        
        logger.info(f"{dataset_name} cleaning complete: {quality_report['quality_grade']} "
                   f"(score: {quality_score:.3f})")
        
        return df, quality_report
    
    def _get_quality_grade(self, score: float) -> str:
        """Convert quality score to letter grade."""
        if score >= 0.95:
            return 'A+'
        elif score >= 0.90:
            return 'A'
        elif score >= 0.85:
            return 'B+'
        elif score >= 0.80:
            return 'B'
        elif score >= 0.75:
            return 'C+'
        elif score >= 0.70:
            return 'C'
        else:
            return 'F'


def clean_retail_data(uk_df: pd.DataFrame, us_df: pd.DataFrame, config: Dict[str, Any]) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """
    Clean UK and US retail datasets.
    
    Args:
        uk_df: UK retail dataframe
        us_df: US retail dataframe
        config: Configuration dictionary
        
    Returns:
        Tuple of (cleaned_uk_df, cleaned_us_df, combined_quality_report)
    """
    cleaner = RetailDataCleaner(config)
    
    # Clean UK data
    uk_cleaned, uk_report = cleaner.clean_dataset(uk_df, 'UK')
    
    # Clean US data
    us_cleaned, us_report = cleaner.clean_dataset(us_df, 'US')
    
    # Combined quality report
    combined_report = {
        'cleaning_timestamp': datetime.utcnow().isoformat(),
        'uk_report': uk_report,
        'us_report': us_report,
        'summary': {
            'uk_quality_score': uk_report['quality_score'],
            'us_quality_score': us_report['quality_score'],
            'overall_quality_score': (uk_report['quality_score'] + us_report['quality_score']) / 2,
            'uk_rows_processed': uk_report['final_rows'],
            'us_rows_processed': us_report['final_rows'],
            'total_rows_processed': uk_report['final_rows'] + us_report['final_rows']
        }
    }
    
    logger.info(f"Data cleaning complete. Overall quality score: "
               f"{combined_report['summary']['overall_quality_score']:.3f}")
    
    return uk_cleaned, us_cleaned, combined_report