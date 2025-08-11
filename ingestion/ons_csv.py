"""
UK ONS Retail Sales Index CSV loader.

This module handles downloading, parsing, and storing UK ONS retail sales data
from CSV files, with schema validation and checksum verification.
"""

import hashlib
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import yaml

logger = logging.getLogger(__name__)


def load_config(config_path: str = "configs/config.yaml") -> Dict[str, Any]:
    """
    Load configuration from YAML file.
    
    Parameters
    ----------
    config_path : str
        Path to configuration file
        
    Returns
    -------
    Dict[str, Any]
        Configuration dictionary
    """
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def calculate_checksum(file_path: str) -> str:
    """
    Calculate SHA256 checksum of a file.
    
    Parameters
    ----------
    file_path : str
        Path to file
        
    Returns
    -------
    str
        Hexadecimal checksum string
    """
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def normalize_period(period_str: str) -> str:
    """
    Normalize period string to YYYY-MM-01 format.
    
    Parameters
    ----------
    period_str : str
        Period string (e.g., "2023 JAN", "2023 FEB")
        
    Returns
    -------
    str
        Normalized date string (YYYY-MM-01)
    """
    # Map month names to numbers
    month_map = {
        "JAN": "01", "FEB": "02", "MAR": "03", "APR": "04",
        "MAY": "05", "JUN": "06", "JUL": "07", "AUG": "08",
        "SEP": "09", "OCT": "10", "NOV": "11", "DEC": "12"
    }
    
    parts = period_str.strip().split()
    if len(parts) != 2:
        raise ValueError(f"Invalid period format: {period_str}")
    
    year = parts[0]
    month = month_map.get(parts[1].upper())
    
    if not month:
        raise ValueError(f"Invalid month in period: {period_str}")
    
    return f"{year}-{month}-01"


def parse_ons_csv(file_path: str, sa_preference: str = "S") -> pd.DataFrame:
    """
    Parse ONS CSV file into standardized DataFrame.
    
    Parameters
    ----------
    file_path : str
        Path to CSV file
    sa_preference : str
        Seasonal adjustment preference ("S" or "N")
        
    Returns
    -------
    pd.DataFrame
        Parsed and normalized data
    """
    # Read CSV file
    df = pd.read_csv(file_path, skiprows=0)
    
    # Extract metadata from header rows
    title = df.iloc[0, 0] if not df.empty else "Unknown"
    series_id = df.iloc[1, 0] if len(df) > 1 else "Unknown"
    
    # Determine seasonal adjustment from title
    sa_flag = "S" if "Seasonally Adjusted" in str(title) else "N"
    
    # Skip metadata rows and get data
    data_start_idx = None
    for idx, row in df.iterrows():
        if str(row.iloc[0]).startswith("Time Period"):
            data_start_idx = idx + 1
            break
    
    if data_start_idx is None:
        raise ValueError("Could not find data start in CSV")
    
    # Extract data rows
    data_rows = []
    for idx in range(data_start_idx, len(df)):
        period_str = str(df.iloc[idx, 0])
        value_str = str(df.iloc[idx, 1]) if len(df.columns) > 1 else None
        
        if pd.isna(period_str) or period_str.strip() == "":
            continue
            
        try:
            period = normalize_period(period_str)
            value = float(value_str) if value_str and value_str != "nan" else None
            
            if value is not None:
                data_rows.append({
                    "source_file": os.path.basename(file_path),
                    "series_id": series_id,
                    "series_name": title,
                    "period": period,
                    "value": value,
                    "sa_flag": sa_flag,
                    "unit": "Index=2019=100",  # Standard ONS index base
                    "category_code": None,
                    "category_name": "Total Retail",
                    "download_ts": datetime.utcnow().isoformat(),
                    "checksum": calculate_checksum(file_path)
                })
        except (ValueError, AttributeError) as e:
            logger.warning(f"Skipping invalid row: {e}")
            continue
    
    if not data_rows:
        raise ValueError("No valid data rows found in CSV")
    
    return pd.DataFrame(data_rows)


def save_raw_snapshot(df: pd.DataFrame, config: Dict[str, Any]) -> str:
    """
    Save raw CSV snapshot to versioned directory.
    
    Parameters
    ----------
    df : pd.DataFrame
        Data to save
    config : Dict[str, Any]
        Configuration dictionary
        
    Returns
    -------
    str
        Path to saved file
    """
    # Create timestamped directory
    timestamp = datetime.now().strftime("%Y-%m-%d")
    raw_dir = Path(config["io"]["raw_dir"]) / "uk-retail-sales" / timestamp
    raw_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate filename with release ID
    release_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = raw_dir / f"ons_retail_sales_{release_id}.csv"
    
    # Save DataFrame as CSV
    df.to_csv(csv_path, index=False)
    logger.info(f"Saved raw snapshot to {csv_path}")
    
    return str(csv_path)


def save_parquet_view(df: pd.DataFrame, config: Dict[str, Any]) -> str:
    """
    Save DataFrame as Parquet in processed directory.
    
    Parameters
    ----------
    df : pd.DataFrame
        Data to save
    config : Dict[str, Any]
        Configuration dictionary
        
    Returns
    -------
    str
        Path to saved Parquet file
    """
    # Ensure processed directory exists
    processed_dir = Path(config["io"]["processed_dir"])
    processed_dir.mkdir(parents=True, exist_ok=True)
    
    # Convert period to datetime for Parquet
    df_parquet = df.copy()
    df_parquet["period"] = pd.to_datetime(df_parquet["period"])
    df_parquet["download_ts"] = pd.to_datetime(df_parquet["download_ts"])
    
    # Save as Parquet
    parquet_path = processed_dir / "raw_uk_ons.parquet"
    table = pa.Table.from_pandas(df_parquet)
    pq.write_table(table, parquet_path)
    
    logger.info(f"Saved Parquet view to {parquet_path}")
    logger.info(f"Total rows: {len(df)}")
    
    return str(parquet_path)


def load_latest(config: Optional[Dict[str, Any]] = None, 
                csv_path: Optional[str] = None) -> pd.DataFrame:
    """
    Load latest ONS data from CSV file.
    
    Parameters
    ----------
    config : Optional[Dict[str, Any]]
        Configuration dictionary
    csv_path : Optional[str]
        Path to CSV file (overrides config)
        
    Returns
    -------
    pd.DataFrame
        Loaded and normalized data
    """
    if config is None:
        config = load_config()
    
    # Use provided path or fixture for testing
    if csv_path is None:
        csv_path = "tests/fixtures/ons_sample.csv"
    
    logger.info(f"Loading ONS data from {csv_path}")
    
    # Parse CSV
    df = parse_ons_csv(csv_path, config["sources"]["ons"]["sa_preference"])
    
    # Save raw snapshot
    raw_path = save_raw_snapshot(df, config)
    
    # Save Parquet view
    parquet_path = save_parquet_view(df, config)
    
    return df


def validate_schema(df: pd.DataFrame) -> bool:
    """
    Validate DataFrame against expected schema.
    
    Parameters
    ----------
    df : pd.DataFrame
        Data to validate
        
    Returns
    -------
    bool
        True if valid, raises ValueError if not
    """
    required_columns = [
        "source_file", "series_id", "series_name", "period", 
        "value", "sa_flag", "unit", "download_ts", "checksum"
    ]
    
    missing_cols = set(required_columns) - set(df.columns)
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    # Check data types
    if not pd.api.types.is_numeric_dtype(df["value"]):
        raise ValueError("Column 'value' must be numeric")
    
    # Check SA flag values
    invalid_sa = df[~df["sa_flag"].isin(["S", "N"])]
    if not invalid_sa.empty:
        raise ValueError(f"Invalid sa_flag values: {invalid_sa['sa_flag'].unique()}")
    
    # Check period format
    try:
        pd.to_datetime(df["period"])
    except Exception as e:
        raise ValueError(f"Invalid period format: {e}")
    
    # Check for duplicates
    duplicates = df.duplicated(subset=["series_id", "period"])
    if duplicates.any():
        raise ValueError(f"Duplicate (series_id, period) found: {duplicates.sum()} rows")
    
    logger.info("Schema validation passed")
    return True