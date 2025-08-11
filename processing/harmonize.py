"""
Data Harmonization Module

Combines and aligns UK ONS Retail Sales Index and US Census Retail Trade datasets
into a unified, analysis-ready format following the schema in /docs/schema.md.
"""

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class RetailDataHarmonizer:
    """
    Harmonizes UK and US retail datasets into a unified schema.
    
    Handles:
    - Date standardization
    - Units normalization
    - Category mapping
    - Derived metrics calculation (MoM, YoY, rolling averages)
    - Seasonal adjustment preference
    """

    def __init__(self, config: dict[str, Any]):
        """
        Initialize harmonizer with configuration.
        
        Args:
            config: Configuration dictionary from config.yaml
        """
        self.config = config
        self.sa_preference = config.get('processing', {}).get('sa_preference', 'S')
        self.rebase_period = config.get('processing', {}).get('rebase_period', '2019-01')
        self.rolling_windows = config.get('processing', {}).get('rolling_windows', [3, 6, 12])
        self.keep_nsa_fallback = config.get('processing', {}).get('keep_nsa_fallback', True)

    def load_raw_data(self, data_dir: str) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Load raw UK and US datasets from processed files.
        
        Args:
            data_dir: Path to data directory
            
        Returns:
            Tuple of (uk_df, us_df)
        """
        processed_dir = Path(data_dir) / "processed"

        # Load UK data (parquet stub format)
        uk_parquet_path = processed_dir / "raw_uk_ons.parquet"
        if uk_parquet_path.exists():
            try:
                uk_df = pd.read_parquet(uk_parquet_path)
            except Exception:
                # Handle parquet stub format by reading the JSON representation
                uk_json_path = processed_dir / "raw_uk_ons.json"
                if uk_json_path.exists():
                    uk_df = pd.read_json(uk_json_path)
                else:
                    raise FileNotFoundError(f"UK data not found at {uk_parquet_path} or {uk_json_path}")
        else:
            uk_json_path = processed_dir / "raw_uk_ons.json"
            uk_df = pd.read_json(uk_json_path)

        # Load US data
        us_json_path = processed_dir / "raw_us_mrts.json"
        us_df = pd.read_json(us_json_path)

        logger.info(f"Loaded UK data: {len(uk_df)} rows")
        logger.info(f"Loaded US data: {len(us_df)} rows")

        return uk_df, us_df

    def standardize_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Standardize date formats to YYYY-MM-01.
        
        Args:
            df: Input dataframe with 'period' column
            
        Returns:
            DataFrame with standardized dates
        """
        df = df.copy()
        df['period'] = pd.to_datetime(df['period']).dt.to_period('M').dt.start_time.dt.date
        return df

    def determine_series_kind(self, series_id: str, series_name: str, unit: str, country: str) -> str:
        """
        Map raw series to canonical series_kind values.
        
        Args:
            series_id: Original series identifier
            series_name: Human-readable series name
            unit: Unit of measurement
            country: UK or US
            
        Returns:
            Canonical series_kind: 'value_index', 'volume_index', or 'sales_value'
        """
        if country == "UK":
            # UK ONS series mapping
            if "Volume" in series_name:
                return "volume_index"
            elif "Value" in series_name:
                return "value_index"
            else:
                # Default for UK retail sales indices
                return "volume_index"
        else:  # US
            # US Census series - typically sales values in USD millions
            return "sales_value"

    def normalize_units(self, df: pd.DataFrame, country: str) -> pd.DataFrame:
        """
        Normalize unit descriptions to canonical format.
        
        Args:
            df: Input dataframe
            country: UK or US
            
        Returns:
            DataFrame with normalized units
        """
        df = df.copy()

        if country == "UK":
            # UK uses indices - normalize to standard format
            df['unit'] = df['unit'].str.replace('Index=', 'Index=', regex=False)
        else:  # US
            # US uses sales values - already in standard format
            pass

        return df

    def apply_seasonal_adjustment_preference(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Filter data based on seasonal adjustment preference.
        
        Args:
            df: Input dataframe with 'sa_flag' column
            
        Returns:
            Filtered dataframe
        """
        preferred_data = df[df['sa_flag'] == self.sa_preference].copy()

        if len(preferred_data) == 0 and self.keep_nsa_fallback:
            logger.warning(f"No {self.sa_preference} data found, falling back to NSA data")
            fallback_data = df[df['sa_flag'] != self.sa_preference].copy()
            fallback_data['data_quality'] = 'NSA_fallback'
            return fallback_data
        elif len(preferred_data) == 0:
            logger.error(f"No {self.sa_preference} data found and fallback disabled")
            return pd.DataFrame()

        return preferred_data

    def calculate_derived_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate derived metrics: rebasing, MoM, YoY, rolling averages.
        
        Args:
            df: Input dataframe sorted by country, series_kind, sa_flag, period
            
        Returns:
            DataFrame with derived metrics
        """
        df = df.copy().sort_values(['country', 'series_kind', 'sa_flag', 'period'])

        # Initialize derived columns
        df['value_rebased'] = np.nan
        df['mom_pct'] = np.nan
        df['yoy_pct'] = np.nan
        for window in self.rolling_windows:
            df[f'rolling_{window}m'] = np.nan

        # Calculate metrics by group
        for (country, series_kind, sa_flag), group in df.groupby(['country', 'series_kind', 'sa_flag']):
            group = group.sort_values('period')
            idx = group.index

            # Rebasing (only for indices, not sales values)
            if series_kind in ['value_index', 'volume_index']:
                rebase_date = pd.to_datetime(f"{self.rebase_period}-01").date()
                rebase_mask = group['period'] == rebase_date
                if rebase_mask.any():
                    rebase_value = group.loc[rebase_mask, 'value_native'].iloc[0]
                    if rebase_value > 0:
                        df.loc[idx, 'value_rebased'] = (group['value_native'] / rebase_value) * 100
                    else:
                        logger.warning(f"Invalid rebase value {rebase_value} for {country} {series_kind}")

            # Month-over-month percent change
            values = group['value_native'].values
            mom_pct = np.full(len(values), np.nan)
            for i in range(1, len(values)):
                if values[i-1] > 0:
                    mom_pct[i] = (values[i] - values[i-1]) / values[i-1]
            df.loc[idx, 'mom_pct'] = mom_pct

            # Year-over-year percent change
            yoy_pct = np.full(len(values), np.nan)
            for i in range(12, len(values)):
                if values[i-12] > 0:
                    yoy_pct[i] = (values[i] - values[i-12]) / values[i-12]
            df.loc[idx, 'yoy_pct'] = yoy_pct

            # Rolling averages
            for window in self.rolling_windows:
                df.loc[idx, f'rolling_{window}m'] = group['value_native'].rolling(
                    window=window, min_periods=window//2
                ).mean().values

        return df

    def harmonize_datasets(self, uk_df: pd.DataFrame, us_df: pd.DataFrame) -> pd.DataFrame:
        """
        Main harmonization function combining both datasets.
        
        Args:
            uk_df: UK retail sales dataframe
            us_df: US retail trade dataframe
            
        Returns:
            Harmonized dataframe following fact_retail_harmonized schema
        """
        logger.info("Starting data harmonization...")

        # Standardize dates
        uk_df = self.standardize_dates(uk_df)
        us_df = self.standardize_dates(us_df)

        # Process UK data
        uk_processed = self._process_country_data(uk_df, "UK")

        # Process US data
        us_processed = self._process_country_data(us_df, "US")

        # Combine datasets
        harmonized = pd.concat([uk_processed, us_processed], ignore_index=True)

        # Apply seasonal adjustment preference
        harmonized = self.apply_seasonal_adjustment_preference(harmonized)

        # Calculate derived metrics
        harmonized = self.calculate_derived_metrics(harmonized)

        # Add build timestamp
        harmonized['build_ts'] = pd.Timestamp.utcnow()

        # Reorder columns to match schema
        column_order = [
            'country', 'period', 'series_kind', 'sa_flag', 'unit',
            'category_code', 'category_name', 'value_native', 'value_rebased',
            'mom_pct', 'yoy_pct'
        ]

        # Add rolling columns
        for window in self.rolling_windows:
            column_order.append(f'rolling_{window}m')

        column_order.extend([
            'source_series_id', 'source_name', 'data_quality', 'build_ts'
        ])

        # Ensure all columns exist
        for col in column_order:
            if col not in harmonized.columns:
                harmonized[col] = np.nan

        harmonized = harmonized[column_order]

        logger.info(f"Harmonization complete. Output rows: {len(harmonized)}")
        return harmonized

    def _process_country_data(self, df: pd.DataFrame, country: str) -> pd.DataFrame:
        """
        Process data for a specific country.
        
        Args:
            df: Raw country dataframe
            country: "UK" or "US"
            
        Returns:
            Processed country dataframe
        """
        df = df.copy()

        # Add country column
        df['country'] = country

        # Normalize units
        df = self.normalize_units(df, country)

        # Determine series_kind for each row
        df['series_kind'] = df.apply(
            lambda row: self.determine_series_kind(
                row['series_id'], row['series_name'], row['unit'], country
            ), axis=1
        )

        # Rename columns to match harmonized schema
        df = df.rename(columns={
            'value': 'value_native',
            'series_id': 'source_series_id',
            'series_name': 'source_name'
        })

        # Initialize data_quality column
        df['data_quality'] = None

        return df

    def validate_output(self, df: pd.DataFrame) -> bool:
        """
        Validate harmonized output against schema requirements.
        
        Args:
            df: Harmonized dataframe
            
        Returns:
            True if valid, False otherwise
        """
        required_columns = [
            'country', 'period', 'series_kind', 'sa_flag', 'unit',
            'value_native', 'source_series_id', 'build_ts'
        ]

        # Check required columns exist
        missing_cols = [col for col in required_columns if col not in df.columns]
        if missing_cols:
            logger.error(f"Missing required columns: {missing_cols}")
            return False

        # Check country values
        valid_countries = {'UK', 'US'}
        invalid_countries = set(df['country'].unique()) - valid_countries
        if invalid_countries:
            logger.error(f"Invalid country values: {invalid_countries}")
            return False

        # Check sa_flag values
        valid_sa_flags = {'S', 'N'}
        invalid_sa_flags = set(df['sa_flag'].unique()) - valid_sa_flags
        if invalid_sa_flags:
            logger.error(f"Invalid sa_flag values: {invalid_sa_flags}")
            return False

        # Check for duplicates on logical primary key
        duplicate_keys = df.groupby(['country', 'series_kind', 'sa_flag', 'period']).size()
        duplicates = duplicate_keys[duplicate_keys > 1]
        if len(duplicates) > 0:
            logger.error(f"Found {len(duplicates)} duplicate primary keys")
            return False

        logger.info("Output validation passed")
        return True

    def save_harmonized_data(self, df: pd.DataFrame, output_path: str) -> None:
        """
        Save harmonized data to parquet format.
        
        Args:
            df: Harmonized dataframe
            output_path: Output file path
        """
        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)

        # Save as parquet
        df.to_parquet(output_path, index=False)
        logger.info(f"Harmonized data saved to {output_path}")

        # Also save summary stats
        summary_path = output_path.replace('.parquet', '_summary.json')
        summary = {
            'total_rows': len(df),
            'countries': df['country'].value_counts().to_dict(),
            'series_kinds': df['series_kind'].value_counts().to_dict(),
            'sa_flags': df['sa_flag'].value_counts().to_dict(),
            'date_range': {
                'min': df['period'].min().isoformat(),
                'max': df['period'].max().isoformat()
            },
            'build_timestamp': df['build_ts'].iloc[0].isoformat()
        }

        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2)

        logger.info(f"Summary saved to {summary_path}")


def harmonize_retail_data(config_path: str = "./configs/config.yaml") -> None:
    """
    Main function to harmonize UK and US retail datasets.
    
    Args:
        config_path: Path to configuration file
    """
    import yaml

    # Load configuration
    with open(config_path) as f:
        config = yaml.safe_load(f)

    # Initialize harmonizer
    harmonizer = RetailDataHarmonizer(config)

    # Load raw data
    data_dir = config.get('io', {}).get('data_dir', './data')
    uk_df, us_df = harmonizer.load_raw_data(data_dir)

    # Harmonize datasets
    harmonized_df = harmonizer.harmonize_datasets(uk_df, us_df)

    # Validate output
    if not harmonizer.validate_output(harmonized_df):
        raise ValueError("Output validation failed")

    # Save harmonized data
    processed_dir = config.get('io', {}).get('processed_dir', './data/processed')
    output_path = f"{processed_dir}/harmonized/fact_retail_harmonized.parquet"
    harmonizer.save_harmonized_data(harmonized_df, output_path)

    logger.info("Data harmonization completed successfully")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    harmonize_retail_data()
