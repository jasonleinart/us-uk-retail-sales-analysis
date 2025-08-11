"""
Parser for flat-format ONS CSV files.

This handles the alternative ONS CSV format where data is in columns
rather than the time-series format.
"""

import hashlib
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

import pandas as pd

logger = logging.getLogger(__name__)


def parse_flat_ons_csv(file_path: str) -> pd.DataFrame:
    """
    Parse flat-format ONS CSV file.
    
    Parameters
    ----------
    file_path : str
        Path to CSV file
        
    Returns
    -------
    pd.DataFrame
        Parsed and normalized data
    """
    # Read CSV
    df = pd.read_csv(file_path)
    
    # The first column appears to be the value
    # Column names from header: v4_1, Data Marking, mmm-yy, Time, countries, Geography, etc.
    
    # Identify key columns
    value_col = df.columns[0]  # First column is the value
    time_col = None
    sa_col = None
    
    # Find time and seasonal adjustment columns
    for col in df.columns:
        if col.lower() in ['time', 'mmm-yy']:
            time_col = col
        if 'seasonal' in col.lower():
            sa_col = col
    
    if time_col is None:
        # Try to find a column with date-like values
        for col in df.columns:
            if df[col].astype(str).str.match(r'\w{3}-\d{2}').any():
                time_col = col
                break
    
    if time_col is None:
        raise ValueError("Could not identify time column")
    
    logger.info(f"Using column '{value_col}' for values")
    logger.info(f"Using column '{time_col}' for time")
    
    # Process rows
    data_rows = []
    for idx, row in df.iterrows():
        try:
            # Parse time (format: MMM-YY)
            time_str = str(row[time_col])
            if '-' in time_str:
                parts = time_str.split('-')
                month_map = {
                    'Jan': '01', 'Feb': '02', 'Mar': '03', 'Apr': '04',
                    'May': '05', 'Jun': '06', 'Jul': '07', 'Aug': '08',
                    'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12'
                }
                month = month_map.get(parts[0], None)
                if month:
                    # Convert 2-digit year to 4-digit
                    year = parts[1]
                    if len(year) == 2:
                        year = '20' + year if int(year) < 50 else '19' + year
                    period = f"{year}-{month}-01"
                else:
                    continue
            else:
                continue
            
            # Get value
            value = float(row[value_col]) if pd.notna(row[value_col]) else None
            if value is None:
                continue
            
            # Determine SA flag
            sa_flag = "S"  # Default to seasonally adjusted
            if sa_col and 'seasonally adjusted' in str(row[sa_col]).lower():
                sa_flag = "S"
            elif sa_col and 'not' in str(row[sa_col]).lower():
                sa_flag = "N"
            
            # Extract other metadata
            geography = row.get('Geography', 'Great Britain')
            category = row.get('UnofficialStandardIndustrialClassification', 'All retailing')
            
            data_rows.append({
                "source_file": os.path.basename(file_path),
                "series_id": "FLAT_ONS",  # Generic ID for flat format
                "series_name": f"UK Retail Sales - {category}",
                "period": period,
                "value": value,
                "sa_flag": sa_flag,
                "unit": "Index",
                "category_code": None,
                "category_name": category[:50] if isinstance(category, str) else "All retail",
                "download_ts": datetime.utcnow().isoformat(),
                "checksum": hashlib.sha256(open(file_path, 'rb').read()).hexdigest()
            })
            
        except Exception as e:
            logger.debug(f"Skipping row {idx}: {e}")
            continue
    
    if not data_rows:
        raise ValueError("No valid data rows found")
    
    logger.info(f"Parsed {len(data_rows)} rows from flat CSV")
    return pd.DataFrame(data_rows)


def load_flat_csv(csv_path: str, config: Dict[str, Any]) -> pd.DataFrame:
    """
    Load and process flat-format ONS CSV.
    
    Parameters
    ----------
    csv_path : str
        Path to CSV file
    config : Dict[str, Any]
        Configuration dictionary
        
    Returns
    -------
    pd.DataFrame
        Processed data
    """
    logger.info(f"Loading flat-format ONS data from {csv_path}")
    
    # Parse CSV
    df = parse_flat_ons_csv(csv_path)
    
    # Save raw snapshot
    timestamp = datetime.now().strftime("%Y-%m-%d")
    raw_dir = Path(config["io"]["raw_dir"]) / "uk-retail-sales" / timestamp
    raw_dir.mkdir(parents=True, exist_ok=True)
    
    release_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    snapshot_path = raw_dir / f"ons_retail_sales_flat_{release_id}.csv"
    df.to_csv(snapshot_path, index=False)
    logger.info(f"Saved snapshot to {snapshot_path}")
    
    # Save as parquet
    processed_dir = Path(config["io"]["processed_dir"])
    processed_dir.mkdir(parents=True, exist_ok=True)
    
    # Save as JSON for compatibility
    json_path = processed_dir / "raw_uk_ons_flat.json"
    df.to_json(json_path, orient='records', indent=2)
    logger.info(f"Saved to {json_path}")
    
    return df