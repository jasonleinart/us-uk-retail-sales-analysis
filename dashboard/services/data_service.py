"""
Data Service Layer for UK vs US Retail Intelligence Dashboard
=============================================================

This module provides centralized data access, validation, and transformation
services for all dashboard components with intelligent caching and error handling.
"""

import pandas as pd
import numpy as np
import json
import yaml
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union
import streamlit as st
import logging
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class DataStatus:
    """Data availability and quality status"""
    available: bool
    file_path: Optional[str]
    last_updated: Optional[datetime]
    records_count: int
    quality_score: float
    error_message: Optional[str] = None

@dataclass
class DataSummary:
    """Summary statistics for a dataset"""
    name: str
    records: int
    countries: List[str]
    date_range: Tuple[str, str]
    metrics_available: List[str]
    completeness: float
    last_build: datetime

class RetailDataService:
    """
    Centralized service for retail data access and management
    Handles harmonized data, outlier analysis, and raw data with intelligent caching
    """
    
    def __init__(self, config_path: str = "configs/config.yaml"):
        # Adjust paths based on current working directory
        current_dir = Path.cwd()
        if current_dir.name == 'dashboard':
            # Running from dashboard subdirectory
            self.config_path = f"../{config_path}"
            base_data_dir = "../data"
        else:
            # Running from project root
            self.config_path = config_path
            base_data_dir = "./data"
            
        self.config = self._load_config()
        self.data_cache = {}
        self.cache_timestamps = {}
        self.base_path = Path(self.config.get('io', {}).get('data_dir', base_data_dir))
        
    def _load_config(self) -> Dict:
        """Load configuration with error handling"""
        try:
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            logger.warning(f"Config file not found: {self.config_path}")
            return self._get_default_config()
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict:
        """Default configuration fallback"""
        return {
            'io': {
                'data_dir': './data',
                'processed_dir': './data/processed'
            },
            'dashboard': {
                'cache_ttl': 3600,
                'default_outlier_treatment': 'flag_only'
            }
        }
    
    def get_harmonized_data(self, outlier_treatment: str = "flag_only") -> pd.DataFrame:
        """
        Load harmonized retail data with specified outlier treatment
        
        Args:
            outlier_treatment: 'flag_only', 'interpolate', 'winsorize', or 'original'
            
        Returns:
            Cleaned and validated DataFrame
        """
        try:
            # Determine file path based on outlier treatment
            if outlier_treatment == "original":
                file_path = self.base_path / 'processed' / 'harmonized' / 'fact_retail_harmonized.parquet'
            else:
                file_path = self.base_path / 'processed' / 'outlier_analysis' / f'fact_retail_harmonized_{outlier_treatment}.parquet'
            
            if not file_path.exists():
                logger.warning(f"File not found: {file_path}, trying fallback")
                # Fallback to original harmonized data
                file_path = self.base_path / 'processed' / 'harmonized' / 'fact_retail_harmonized.parquet'
                
            if not file_path.exists():
                raise FileNotFoundError(f"No harmonized data found at {file_path}")
            
            # Load data
            df = pd.read_parquet(file_path)
            
            # Validate and clean data
            df = self._validate_harmonized_data(df)
            
            logger.info(f"Loaded harmonized data: {len(df)} records from {file_path}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading harmonized data: {e}")
            return pd.DataFrame()
    
    def _validate_harmonized_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate and clean harmonized data"""
        if df.empty:
            return df
        
        # Convert period to datetime
        if 'period' in df.columns:
            df['period'] = pd.to_datetime(df['period'])
        
        # Sort by country and period
        df = df.sort_values(['country', 'period'])
        
        # Remove duplicate records
        original_count = len(df)
        df = df.drop_duplicates(subset=['country', 'period', 'series_kind'], keep='last')
        if len(df) < original_count:
            logger.warning(f"Removed {original_count - len(df)} duplicate records")
        
        # Validate required columns
        required_columns = ['country', 'period', 'value_native', 'series_kind']
        missing_columns = set(required_columns) - set(df.columns)
        if missing_columns:
            logger.error(f"Missing required columns: {missing_columns}")
        
        return df
    
    def get_data_status(self) -> Dict[str, DataStatus]:
        """Get comprehensive data availability and quality status"""
        status_dict = {}
        
        # Check harmonized data variants
        harmonized_files = {
            'original': 'harmonized/fact_retail_harmonized.parquet',
            'flag_only': 'outlier_analysis/fact_retail_harmonized_flag_only.parquet',
            'interpolate': 'outlier_analysis/fact_retail_harmonized_interpolate.parquet',
            'winsorize': 'outlier_analysis/fact_retail_harmonized_winsorize.parquet'
        }
        
        for variant, relative_path in harmonized_files.items():
            file_path = self.base_path / 'processed' / relative_path
            status_dict[f'harmonized_{variant}'] = self._check_file_status(file_path, variant)
        
        # Check forecast data
        forecast_path = self.base_path / 'processed' / 'forecasts'
        status_dict['forecasts'] = self._check_forecast_status(forecast_path)
        
        # Check correlation analysis
        corr_path = self.base_path / 'processed' / 'correlation_analysis'
        status_dict['correlation'] = self._check_analysis_status(corr_path)
        
        return status_dict
    
    def _check_file_status(self, file_path: Path, variant: str) -> DataStatus:
        """Check status of a specific data file"""
        try:
            if not file_path.exists():
                return DataStatus(
                    available=False,
                    file_path=str(file_path),
                    last_updated=None,
                    records_count=0,
                    quality_score=0.0,
                    error_message=f"File not found: {file_path}"
                )
            
            # Get file metadata
            stat = file_path.stat()
            last_updated = datetime.fromtimestamp(stat.st_mtime)
            
            # Load and analyze data
            if file_path.suffix == '.parquet':
                df = pd.read_parquet(file_path)
                quality_score = self._calculate_data_quality_score(df)
            else:
                df = pd.DataFrame()
                quality_score = 0.5  # Unknown quality for non-parquet files
            
            return DataStatus(
                available=True,
                file_path=str(file_path),
                last_updated=last_updated,
                records_count=len(df),
                quality_score=quality_score
            )
            
        except Exception as e:
            return DataStatus(
                available=False,
                file_path=str(file_path),
                last_updated=None,
                records_count=0,
                quality_score=0.0,
                error_message=str(e)
            )
    
    def _check_forecast_status(self, forecast_dir: Path) -> DataStatus:
        """Check status of forecast data"""
        try:
            if not forecast_dir.exists():
                return DataStatus(
                    available=False,
                    file_path=str(forecast_dir),
                    last_updated=None,
                    records_count=0,
                    quality_score=0.0,
                    error_message="Forecast directory not found"
                )
            
            # Look for forecast files
            forecast_files = list(forecast_dir.rglob('*.json')) + list(forecast_dir.rglob('*.parquet'))
            
            if not forecast_files:
                return DataStatus(
                    available=False,
                    file_path=str(forecast_dir),
                    last_updated=None,
                    records_count=0,
                    quality_score=0.0,
                    error_message="No forecast files found"
                )
            
            # Get latest file
            latest_file = max(forecast_files, key=lambda x: x.stat().st_mtime)
            last_updated = datetime.fromtimestamp(latest_file.stat().st_mtime)
            
            return DataStatus(
                available=True,
                file_path=str(forecast_dir),
                last_updated=last_updated,
                records_count=len(forecast_files),
                quality_score=0.8  # Forecasts available but may not be complete
            )
            
        except Exception as e:
            return DataStatus(
                available=False,
                file_path=str(forecast_dir),
                last_updated=None,
                records_count=0,
                quality_score=0.0,
                error_message=str(e)
            )
    
    def _check_analysis_status(self, analysis_dir: Path) -> DataStatus:
        """Check status of analysis results"""
        try:
            if not analysis_dir.exists():
                return DataStatus(
                    available=False,
                    file_path=str(analysis_dir),
                    last_updated=None,
                    records_count=0,
                    quality_score=0.0,
                    error_message="Analysis directory not found"
                )
            
            # Look for analysis files
            analysis_files = list(analysis_dir.rglob('*.json')) + list(analysis_dir.rglob('*.csv'))
            
            if analysis_files:
                latest_file = max(analysis_files, key=lambda x: x.stat().st_mtime)
                last_updated = datetime.fromtimestamp(latest_file.stat().st_mtime)
                
                return DataStatus(
                    available=True,
                    file_path=str(analysis_dir),
                    last_updated=last_updated,
                    records_count=len(analysis_files),
                    quality_score=0.9  # Analysis results are typically high quality
                )
            
            return DataStatus(
                available=False,
                file_path=str(analysis_dir),
                last_updated=None,
                records_count=0,
                quality_score=0.0,
                error_message="No analysis files found"
            )
            
        except Exception as e:
            return DataStatus(
                available=False,
                file_path=str(analysis_dir),
                last_updated=None,
                records_count=0,
                quality_score=0.0,
                error_message=str(e)
            )
    
    def _calculate_data_quality_score(self, df: pd.DataFrame) -> float:
        """Calculate overall data quality score (0-1)"""
        if df.empty:
            return 0.0
        
        scores = []
        
        # Completeness score
        total_cells = df.size
        missing_cells = df.isnull().sum().sum()
        completeness = 1 - (missing_cells / total_cells) if total_cells > 0 else 0
        scores.append(completeness)
        
        # Consistency score (no duplicate keys)
        if 'country' in df.columns and 'period' in df.columns:
            key_columns = ['country', 'period']
            if 'series_kind' in df.columns:
                key_columns.append('series_kind')
                
            total_records = len(df)
            unique_records = len(df.drop_duplicates(subset=key_columns))
            consistency = unique_records / total_records if total_records > 0 else 0
            scores.append(consistency)
        
        # Validity score (reasonable value ranges)
        validity_score = 1.0  # Default to perfect if no validation rules
        
        if 'value_native' in df.columns:
            # Check for reasonable value ranges (no negative indices, reasonable scale)
            negative_values = (df['value_native'] < 0).sum()
            extreme_values = (df['value_native'] > df['value_native'].quantile(0.99) * 10).sum()
            invalid_count = negative_values + extreme_values
            validity_score = 1 - (invalid_count / len(df)) if len(df) > 0 else 0
            
        scores.append(validity_score)
        
        # Return weighted average
        weights = [0.4, 0.4, 0.2]  # Completeness, consistency, validity
        return sum(score * weight for score, weight in zip(scores, weights))
    
    def get_data_summary(self) -> DataSummary:
        """Get comprehensive data summary for dashboard overview"""
        try:
            df = self.get_harmonized_data()
            
            if df.empty:
                return DataSummary(
                    name="Harmonized Retail Data",
                    records=0,
                    countries=[],
                    date_range=("No data", "No data"),
                    metrics_available=[],
                    completeness=0.0,
                    last_build=datetime.now()
                )
            
            # Calculate summary statistics
            countries = sorted(df['country'].unique().tolist())
            date_range = (
                df['period'].min().strftime('%Y-%m'),
                df['period'].max().strftime('%Y-%m')
            )
            
            # Available metrics
            metric_columns = ['value_native', 'value_rebased', 'mom_pct', 'yoy_pct', 'rolling_3m', 'rolling_6m', 'rolling_12m']
            metrics_available = [col for col in metric_columns if col in df.columns and df[col].notna().any()]
            
            # Completeness calculation
            required_fields = ['value_native', 'country', 'period', 'series_kind']
            available_fields = [col for col in required_fields if col in df.columns]
            completeness = len(available_fields) / len(required_fields)
            
            # Last build timestamp (from file modification or build_ts column)
            last_build = datetime.now()
            if 'build_ts' in df.columns and df['build_ts'].notna().any():
                last_build = df['build_ts'].max()
            
            return DataSummary(
                name="UK vs US Harmonized Retail Data",
                records=len(df),
                countries=countries,
                date_range=date_range,
                metrics_available=metrics_available,
                completeness=completeness,
                last_build=last_build
            )
            
        except Exception as e:
            logger.error(f"Error generating data summary: {e}")
            return DataSummary(
                name="Error Loading Data",
                records=0,
                countries=[],
                date_range=("Error", "Error"),
                metrics_available=[],
                completeness=0.0,
                last_build=datetime.now()
            )

class DataQualityService:
    """Service for data quality monitoring and reporting"""
    
    def __init__(self, data_service: RetailDataService):
        self.data_service = data_service
    
    def get_quality_report(self) -> Dict[str, Any]:
        """Generate comprehensive data quality report"""
        df = self.data_service.get_harmonized_data()
        
        if df.empty:
            return self._empty_quality_report()
        
        report = {
            'overall_score': self.data_service._calculate_data_quality_score(df),
            'record_count': len(df),
            'completeness': self._analyze_completeness(df),
            'consistency': self._analyze_consistency(df),
            'validity': self._analyze_validity(df),
            'freshness': self._analyze_freshness(df),
            'coverage': self._analyze_coverage(df),
            'issues': self._identify_issues(df),
            'recommendations': self._generate_recommendations(df)
        }
        
        return report
    
    def _analyze_completeness(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze data completeness by field"""
        completeness = {}
        
        for column in df.columns:
            if df[column].dtype in ['object', 'datetime64[ns]']:
                # For categorical/date columns, check for non-null values
                completeness[column] = {
                    'missing_count': df[column].isnull().sum(),
                    'missing_percentage': (df[column].isnull().sum() / len(df)) * 100,
                    'completeness_score': 1 - (df[column].isnull().sum() / len(df))
                }
            else:
                # For numeric columns, also check for meaningful values
                missing_or_zero = (df[column].isnull()) | (df[column] == 0)
                completeness[column] = {
                    'missing_count': df[column].isnull().sum(),
                    'missing_or_zero_count': missing_or_zero.sum(),
                    'missing_percentage': (df[column].isnull().sum() / len(df)) * 100,
                    'completeness_score': 1 - (df[column].isnull().sum() / len(df))
                }
        
        return completeness
    
    def _analyze_consistency(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze data consistency across key dimensions"""
        consistency = {}
        
        # Check for duplicate records
        if all(col in df.columns for col in ['country', 'period', 'series_kind']):
            total_records = len(df)
            unique_records = len(df.drop_duplicates(subset=['country', 'period', 'series_kind']))
            consistency['duplicate_records'] = {
                'total_records': total_records,
                'unique_records': unique_records,
                'duplicate_count': total_records - unique_records,
                'consistency_score': unique_records / total_records if total_records > 0 else 0
            }
        
        # Check for consistent series across countries
        if 'country' in df.columns and 'series_kind' in df.columns:
            country_series = df.groupby('country')['series_kind'].nunique()
            consistency['series_consistency'] = {
                'series_per_country': country_series.to_dict(),
                'consistent': country_series.nunique() <= 1  # All countries have same number of series
            }
        
        return consistency
    
    def _analyze_validity(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze data validity and detect anomalies"""
        validity = {}
        
        # Check numeric columns for reasonable ranges
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_columns:
            if col in df.columns and df[col].notna().any():
                col_data = df[col].dropna()
                
                validity[col] = {
                    'min_value': float(col_data.min()),
                    'max_value': float(col_data.max()),
                    'mean_value': float(col_data.mean()),
                    'std_value': float(col_data.std()),
                    'negative_count': int((col_data < 0).sum()),
                    'zero_count': int((col_data == 0).sum()),
                    'outlier_count': int(self._count_outliers(col_data))
                }
        
        return validity
    
    def _analyze_freshness(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze data freshness and recency"""
        freshness = {}
        
        if 'period' in df.columns and not df.empty:
            latest_period = df['period'].max()
            earliest_period = df['period'].min()
            days_since_latest = (datetime.now() - latest_period).days
            
            freshness = {
                'latest_period': latest_period.strftime('%Y-%m-%d'),
                'earliest_period': earliest_period.strftime('%Y-%m-%d'),
                'days_since_latest': days_since_latest,
                'freshness_score': self._calculate_freshness_score(days_since_latest),
                'status': self._get_freshness_status(days_since_latest)
            }
        
        if 'build_ts' in df.columns and df['build_ts'].notna().any():
            latest_build = df['build_ts'].max()
            # Handle timezone-aware datetime
            if latest_build.tz is not None:
                current_time = datetime.now(latest_build.tz)
            else:
                current_time = datetime.now()
            hours_since_build = (current_time - latest_build).total_seconds() / 3600
            
            freshness['build_freshness'] = {
                'latest_build': latest_build.strftime('%Y-%m-%d %H:%M:%S'),
                'hours_since_build': hours_since_build,
                'build_freshness_score': max(0, 1 - (hours_since_build / 168))  # Fresh for 1 week
            }
        
        return freshness
    
    def _analyze_coverage(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze data coverage across time and dimensions"""
        coverage = {}
        
        if df.empty:
            return coverage
        
        # Time coverage
        if 'period' in df.columns:
            periods = df['period'].sort_values()
            expected_periods = pd.date_range(start=periods.min(), end=periods.max(), freq='MS')
            actual_periods = set(periods.dt.to_period('M'))
            expected_periods_set = set(expected_periods.to_period('M'))
            
            coverage['time_coverage'] = {
                'total_months_expected': len(expected_periods),
                'total_months_actual': len(actual_periods),
                'missing_months': len(expected_periods_set - actual_periods),
                'coverage_percentage': (len(actual_periods) / len(expected_periods)) * 100 if expected_periods_set else 0
            }
        
        # Country coverage
        if 'country' in df.columns:
            countries = df['country'].value_counts()
            coverage['country_coverage'] = {
                'countries_available': countries.index.tolist(),
                'records_per_country': countries.to_dict(),
                'balanced_coverage': countries.std() / countries.mean() if countries.mean() > 0 else float('inf')
            }
        
        return coverage
    
    def _identify_issues(self, df: pd.DataFrame) -> List[Dict[str, str]]:
        """Identify specific data quality issues"""
        issues = []
        
        # Missing critical data
        critical_columns = ['country', 'period', 'value_native']
        for col in critical_columns:
            if col not in df.columns:
                issues.append({
                    'severity': 'critical',
                    'type': 'missing_column',
                    'description': f"Critical column '{col}' is missing",
                    'recommendation': f"Ensure data pipeline includes {col}"
                })
            elif df[col].isnull().any():
                missing_count = df[col].isnull().sum()
                issues.append({
                    'severity': 'high' if missing_count > len(df) * 0.1 else 'medium',
                    'type': 'missing_values',
                    'description': f"Column '{col}' has {missing_count} missing values ({missing_count/len(df)*100:.1f}%)",
                    'recommendation': f"Investigate missing values in {col}"
                })
        
        # Duplicate records
        if all(col in df.columns for col in ['country', 'period', 'series_kind']):
            duplicates = df.duplicated(subset=['country', 'period', 'series_kind']).sum()
            if duplicates > 0:
                issues.append({
                    'severity': 'medium',
                    'type': 'duplicate_records',
                    'description': f"Found {duplicates} duplicate records",
                    'recommendation': "Remove duplicate records to avoid double-counting"
                })
        
        # Data freshness
        if 'period' in df.columns and not df.empty:
            days_old = (datetime.now() - df['period'].max()).days
            if days_old > 60:
                issues.append({
                    'severity': 'medium',
                    'type': 'stale_data',
                    'description': f"Latest data is {days_old} days old",
                    'recommendation': "Update data pipeline to get more recent data"
                })
        
        return issues
    
    def _generate_recommendations(self, df: pd.DataFrame) -> List[str]:
        """Generate actionable recommendations for improving data quality"""
        recommendations = []
        
        # Based on completeness analysis
        completeness = self._analyze_completeness(df)
        for col, info in completeness.items():
            if info['completeness_score'] < 0.8:
                recommendations.append(f"Improve data collection for '{col}' (currently {info['completeness_score']:.1%} complete)")
        
        # Based on coverage analysis
        coverage = self._analyze_coverage(df)
        if 'time_coverage' in coverage and coverage['time_coverage']['coverage_percentage'] < 90:
            recommendations.append("Fill gaps in time series data to improve trend analysis accuracy")
        
        # Based on freshness analysis
        freshness = self._analyze_freshness(df)
        if freshness.get('freshness_score', 1) < 0.7:
            recommendations.append("Establish more frequent data refresh schedule")
        
        return recommendations
    
    def _count_outliers(self, series: pd.Series, method: str = 'iqr') -> int:
        """Count outliers using specified method"""
        if method == 'iqr':
            Q1 = series.quantile(0.25)
            Q3 = series.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            return ((series < lower_bound) | (series > upper_bound)).sum()
        elif method == 'zscore':
            z_scores = np.abs((series - series.mean()) / series.std())
            return (z_scores > 3).sum()
        else:
            return 0
    
    def _calculate_freshness_score(self, days_since_latest: int) -> float:
        """Calculate freshness score based on days since latest data"""
        if days_since_latest <= 7:
            return 1.0
        elif days_since_latest <= 30:
            return 0.8
        elif days_since_latest <= 90:
            return 0.6
        else:
            return 0.4
    
    def _get_freshness_status(self, days_since_latest: int) -> str:
        """Get human-readable freshness status"""
        if days_since_latest <= 7:
            return "fresh"
        elif days_since_latest <= 30:
            return "recent"
        elif days_since_latest <= 90:
            return "stale"
        else:
            return "very_stale"
    
    def _empty_quality_report(self) -> Dict[str, Any]:
        """Return empty quality report structure"""
        return {
            'overall_score': 0.0,
            'record_count': 0,
            'completeness': {},
            'consistency': {},
            'validity': {},
            'freshness': {},
            'coverage': {},
            'issues': [{'severity': 'critical', 'type': 'no_data', 'description': 'No data available', 'recommendation': 'Run data ingestion pipeline'}],
            'recommendations': ['Run data ingestion and processing pipeline to populate dashboard']
        }

# Export classes for easy import
__all__ = ['RetailDataService', 'DataQualityService', 'DataStatus', 'DataSummary']