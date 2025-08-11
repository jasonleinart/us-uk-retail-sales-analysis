"""
US Census Bureau Monthly Retail Trade Survey (MRTS) API client.

This module handles fetching retail trade data from the US Census Bureau API
with retry logic, rate limiting, and schema validation.
"""

import hashlib
import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


def get_api_key() -> str:
    """
    Get Census API key from environment.
    
    Returns
    -------
    str
        API key
        
    Raises
    ------
    ValueError
        If CENSUS_API_KEY not found in environment
    """
    api_key = os.environ.get("CENSUS_API_KEY")
    if not api_key:
        raise ValueError(
            "CENSUS_API_KEY not found in environment. "
            "Please set it or add to .env file. "
            "Get your key from: https://api.census.gov/data/key_signup.html"
        )
    return api_key


def create_session(max_retries: int = 3, backoff_factor: float = 1.0) -> requests.Session:
    """
    Create requests session with retry logic.
    
    Parameters
    ----------
    max_retries : int
        Maximum number of retries
    backoff_factor : float
        Backoff factor for exponential retry delay
        
    Returns
    -------
    requests.Session
        Configured session
    """
    session = requests.Session()
    retry = Retry(
        total=max_retries,
        read=max_retries,
        connect=max_retries,
        backoff_factor=backoff_factor,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=["GET"]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def normalize_period_census(year_month: str) -> str:
    """
    Normalize Census period to YYYY-MM-01 format.
    
    Parameters
    ----------
    year_month : str
        Period string (e.g., "2023-01", "202301", "2023M01")
        
    Returns
    -------
    str
        Normalized date string (YYYY-MM-01)
    """
    # Remove any 'M' separator
    year_month = year_month.replace("M", "")
    
    # Handle YYYY-MM format
    if "-" in year_month:
        parts = year_month.split("-")
        if len(parts) == 2:
            return f"{parts[0]}-{parts[1]:0>2}-01"
    
    # Handle YYYYMM format
    if len(year_month) == 6:
        return f"{year_month[:4]}-{year_month[4:6]}-01"
    
    # Handle YYYY-MM-DD format (already normalized)
    if len(year_month) == 10 and year_month.count("-") == 2:
        return year_month[:10]
    
    raise ValueError(f"Cannot normalize period: {year_month}")


def fetch_mrts_data(
    config: Dict[str, Any],
    api_key: Optional[str] = None,
    start_date: str = "2015-01",
    end_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Fetch MRTS data from Census API.
    
    Parameters
    ----------
    config : Dict[str, Any]
        Configuration dictionary
    api_key : Optional[str]
        API key (if not provided, reads from environment)
    start_date : str
        Start date (YYYY-MM format)
    end_date : Optional[str]
        End date (if not provided, fetches all available)
        
    Returns
    -------
    Dict[str, Any]
        API response data
    """
    if api_key is None:
        api_key = get_api_key()
    
    # Build API URL
    base_url = config["sources"]["census"]["api_base"]
    
    # Build query parameters
    params = {
        "get": "cell_value,time_slot_id,category_code,data_type_code,seasonally_adj",
        "for": "us:*",
        "time": f"from {start_date}",
        "key": api_key,
        "category_code": "44X72",  # Retail & food services
        "data_type_code": "SM"  # Sales Monthly
        # Don't filter by seasonally_adj to get both
    }
    
    if end_date:
        params["time"] = f"from {start_date} to {end_date}"
    
    logger.info(f"Fetching MRTS data from {base_url}")
    logger.info(f"Time range: {params['time']}")
    
    # Create session with retries
    session = create_session(
        max_retries=config["network"]["max_retries"],
        backoff_factor=config["network"]["backoff_min"]
    )
    
    try:
        response = session.get(
            base_url,
            params=params,
            timeout=config["network"]["timeout_s"]
        )
        response.raise_for_status()
        
        data = response.json()
        logger.info(f"Retrieved {len(data) - 1 if data else 0} data rows")
        
        return {
            "data": data,
            "params": params,
            "url": response.url,
            "status_code": response.status_code
        }
        
    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed: {e}")
        raise
    finally:
        session.close()


def parse_mrts_response(response_data: Dict[str, Any]) -> pd.DataFrame:
    """
    Parse MRTS API response into DataFrame.
    
    Parameters
    ----------
    response_data : Dict[str, Any]
        API response data
        
    Returns
    -------
    pd.DataFrame
        Parsed data
    """
    data = response_data["data"]
    
    if not data or len(data) < 2:
        raise ValueError("No data in API response")
    
    # First row is headers
    headers = data[0]
    rows = data[1:]
    
    # Create DataFrame
    df = pd.DataFrame(rows, columns=headers)
    
    # Parse into our schema
    data_rows = []
    for _, row in df.iterrows():
        try:
            # Extract fields - try multiple column names
            # In the real API, 'time' has the period
            period_str = row.get("time", row.get("time_slot_id", row.get("time_period", "")))
            value_str = row.get("cell_value", row.get("value", ""))
            sa_str = row.get("seasonally_adj", "yes")
            
            # Normalize period
            period = normalize_period_census(str(period_str))
            
            # Parse value
            value = float(value_str) if value_str and value_str != "null" else None
            if value is None:
                continue
            
            # Determine SA flag
            sa_flag = "S" if sa_str.lower() in ["yes", "true", "1"] else "N"
            
            data_rows.append({
                "source_file": "census_api_response",
                "series_id": "MRTS_44X72_SM",
                "series_name": "US Monthly Retail Trade - Total",
                "period": period,
                "value": value,
                "sa_flag": sa_flag,
                "unit": "USD_millions",
                "category_code": "44X72",
                "category_name": "Retail & Food Services",
                "download_ts": datetime.utcnow().isoformat(),
                "api_params": json.dumps(response_data["params"]),
                "checksum": hashlib.sha256(
                    json.dumps(response_data["data"]).encode()
                ).hexdigest()
            })
            
        except Exception as e:
            logger.debug(f"Skipping row: {e}")
            continue
    
    if not data_rows:
        raise ValueError("No valid data rows parsed from response")
    
    logger.info(f"Parsed {len(data_rows)} rows from API response")
    return pd.DataFrame(data_rows)


def save_raw_response(response_data: Dict[str, Any], config: Dict[str, Any]) -> str:
    """
    Save raw API response to disk.
    
    Parameters
    ----------
    response_data : Dict[str, Any]
        API response data
    config : Dict[str, Any]
        Configuration dictionary
        
    Returns
    -------
    str
        Path to saved file
    """
    # Create timestamped directory
    timestamp = datetime.now().strftime("%Y-%m-%d")
    raw_dir = Path(config["io"]["raw_dir"]) / "us-retail-trade" / timestamp
    raw_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate filename with params hash
    params_str = json.dumps(response_data["params"], sort_keys=True)
    params_hash = hashlib.md5(params_str.encode()).hexdigest()[:8]
    
    release_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = raw_dir / f"mrts_{params_hash}_{release_id}.json"
    
    # Save response
    with open(json_path, "w") as f:
        json.dump(response_data, f, indent=2)
    
    logger.info(f"Saved raw response to {json_path}")
    return str(json_path)


def save_processed_data(df: pd.DataFrame, config: Dict[str, Any]) -> str:
    """
    Save processed DataFrame.
    
    Parameters
    ----------
    df : pd.DataFrame
        Processed data
    config : Dict[str, Any]
        Configuration dictionary
        
    Returns
    -------
    str
        Path to saved file
    """
    # Ensure processed directory exists
    processed_dir = Path(config["io"]["processed_dir"])
    processed_dir.mkdir(parents=True, exist_ok=True)
    
    # Save as JSON
    json_path = processed_dir / "raw_us_mrts.json"
    df.to_json(json_path, orient="records", indent=2, date_format="iso")
    
    logger.info(f"Saved processed data to {json_path}")
    logger.info(f"Total rows: {len(df)}")
    
    return str(json_path)


def fetch(
    config: Dict[str, Any],
    api_key: Optional[str] = None,
    start_date: str = "2015-01",
    end_date: Optional[str] = None,
    use_mock: bool = False
) -> pd.DataFrame:
    """
    Main entry point to fetch US Census MRTS data.
    
    Parameters
    ----------
    config : Dict[str, Any]
        Configuration dictionary
    api_key : Optional[str]
        API key (if not provided, reads from environment)
    start_date : str
        Start date (YYYY-MM format)
    end_date : Optional[str]
        End date
    use_mock : bool
        Use mock data instead of real API
        
    Returns
    -------
    pd.DataFrame
        Fetched and processed data
    """
    if use_mock:
        logger.info("Using mock Census data from fixture")
        # Load fixture
        fixture_path = Path("tests/fixtures/census_sample.json")
        with open(fixture_path, "r") as f:
            fixture_data = json.load(f)
        
        # Format mock response to match API structure
        mock_response = {
            "data": fixture_data["data"],
            "params": {"mock": True},
            "url": "mock://census",
            "status_code": 200
        }
        
        # Ensure headers are present
        if mock_response["data"]:
            # Check if first row is headers
            first_row = mock_response["data"][0]
            if isinstance(first_row, list) and len(first_row) >= 3:
                # Check if it looks like headers
                if not any(item in ["time_slot_id", "time_period", "cell_value"] for item in first_row):
                    # Add headers
                    headers = fixture_data.get("headers", 
                        ["time_period", "category_code", "seasonally_adj", "cell_value", "error_value"])
                    mock_response["data"] = [headers] + mock_response["data"]
    else:
        logger.info("Fetching real Census API data")
        mock_response = fetch_mrts_data(config, api_key, start_date, end_date)
    
    # Parse response
    df = parse_mrts_response(mock_response)
    
    # Save raw response
    raw_path = save_raw_response(mock_response, config)
    
    # Save processed data
    processed_path = save_processed_data(df, config)
    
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
        "value", "sa_flag", "unit", "download_ts", "api_params", "checksum"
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
    
    logger.info("Schema validation passed")
    return True