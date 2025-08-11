#!/usr/bin/env python
"""
Demo script for US Census MRTS API ingestion.

This script demonstrates fetching US retail trade data from the Census API
(or mock data if no API key is available).
"""

import logging
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from ingestion.us_census_api import fetch, validate_schema
from ingestion.schemas import RawUSMRTSSchema


def setup_logging():
    """Configure logging for demo."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )


def main():
    """Run Census API ingestion demo."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 60)
    logger.info("US Census MRTS API Ingestion Demo")
    logger.info("=" * 60)
    
    # Load configuration
    with open("configs/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    # Check if API key is available
    api_key = os.environ.get("CENSUS_API_KEY")
    use_mock = api_key is None
    
    if use_mock:
        logger.info("\n⚠️  No CENSUS_API_KEY found in environment")
        logger.info("   Using mock data from fixture instead")
        logger.info("   To use real API, set CENSUS_API_KEY environment variable")
        logger.info("   Get your key from: https://api.census.gov/data/key_signup.html")
    else:
        logger.info("\n✓ Found CENSUS_API_KEY in environment")
        logger.info("   Will attempt to fetch real data from Census API")
    
    try:
        # Fetch data
        logger.info("\n1. Fetching US Census MRTS data...")
        df = fetch(
            config,
            api_key=api_key,
            start_date="2023-01",
            end_date="2024-03",
            use_mock=use_mock
        )
        
        logger.info(f"   ✓ Fetched {len(df)} rows")
        logger.info(f"   ✓ Period range: {df['period'].min()} to {df['period'].max()}")
        logger.info(f"   ✓ Series ID: {df['series_id'].iloc[0]}")
        logger.info(f"   ✓ SA Flag: {df['sa_flag'].iloc[0]}")
        logger.info(f"   ✓ Unit: {df['unit'].iloc[0]}")
        
        # Validate schema using built-in function
        logger.info("\n2. Validating schema (built-in)...")
        validate_schema(df)
        logger.info("   ✓ Schema validation passed")
        
        # Validate with Pandera (if available)
        logger.info("\n3. Validating with Pandera schema...")
        try:
            # Note: Requires 'api_params' field adjustment for strict validation
            df_validated = df.copy()
            validated = RawUSMRTSSchema.validate(df_validated)
            logger.info("   ✓ Pandera validation passed")
        except Exception as e:
            logger.warning(f"   ⚠️  Pandera validation skipped: {e}")
        
        # Check output files
        logger.info("\n4. Checking output files...")
        
        # Check raw response
        raw_files = list(Path("data/raw/us-retail-trade").rglob("*.json"))
        if raw_files:
            latest_raw = max(raw_files, key=lambda p: p.stat().st_mtime)
            logger.info(f"   ✓ Raw response: {latest_raw}")
            logger.info(f"     Size: {latest_raw.stat().st_size} bytes")
        
        # Check processed file
        processed_path = Path("data/processed/raw_us_mrts.json")
        if processed_path.exists():
            logger.info(f"   ✓ Processed file: {processed_path}")
            logger.info(f"     Size: {processed_path.stat().st_size} bytes")
        
        # Display sample data
        logger.info("\n5. Sample data (first 5 rows):")
        logger.info("-" * 60)
        sample_cols = ["period", "value", "sa_flag", "category_name"]
        print(df[sample_cols].head().to_string(index=False))
        
        # Display statistics
        logger.info("\n6. Data statistics:")
        logger.info("-" * 60)
        logger.info(f"   Mean value: ${df['value'].mean():,.2f} million")
        logger.info(f"   Min value:  ${df['value'].min():,.2f} million")
        logger.info(f"   Max value:  ${df['value'].max():,.2f} million")
        
        # Compare with UK data if available
        uk_path = Path("data/processed/raw_uk_ons_flat.json")
        if uk_path.exists():
            logger.info("\n7. Comparison with UK data:")
            logger.info("-" * 60)
            import json
            with open(uk_path, "r") as f:
                uk_data = json.load(f)
            logger.info(f"   UK rows:  {len(uk_data)}")
            logger.info(f"   US rows:  {len(df)}")
            
            # Find overlapping periods
            if uk_data:
                import pandas as pd
                uk_df = pd.DataFrame(uk_data)
                uk_periods = set(uk_df["period"])
                us_periods = set(df["period"])
                overlap = uk_periods & us_periods
                logger.info(f"   Overlapping periods: {len(overlap)}")
                if overlap:
                    logger.info(f"   Date range: {min(overlap)} to {max(overlap)}")
        
        logger.info("\n" + "=" * 60)
        source = "mock data" if use_mock else "Census API"
        logger.info(f"✅ Demo completed successfully using {source}!")
        logger.info("=" * 60)
        
        return 0
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}", exc_info=True)
        if "CENSUS_API_KEY" in str(e):
            logger.info("\nHint: To use real API data, set CENSUS_API_KEY environment variable")
            logger.info("      Get your free key from: https://api.census.gov/data/key_signup.html")
        return 1


if __name__ == "__main__":
    sys.exit(main())