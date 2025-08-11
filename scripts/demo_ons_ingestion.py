#!/usr/bin/env python
"""
Demo script for ONS CSV ingestion.

This script demonstrates loading UK ONS retail sales data from a fixture file,
validating it against the schema, and saving it as both raw snapshot and Parquet.
"""

import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from ingestion.ons_csv import load_latest, validate_schema
from ingestion.schemas import RawUKONSSchema


def setup_logging():
    """Configure logging for demo."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )


def main():
    """Run ONS ingestion demo."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 60)
    logger.info("ONS CSV Ingestion Demo")
    logger.info("=" * 60)
    
    try:
        # Load data from fixture
        logger.info("\n1. Loading ONS data from fixture...")
        csv_path = "tests/fixtures/ons_sample.csv"
        df = load_latest(csv_path=csv_path)
        
        logger.info(f"   ✓ Loaded {len(df)} rows")
        logger.info(f"   ✓ Period range: {df['period'].min()} to {df['period'].max()}")
        logger.info(f"   ✓ Series ID: {df['series_id'].iloc[0]}")
        logger.info(f"   ✓ SA Flag: {df['sa_flag'].iloc[0]}")
        
        # Validate schema using built-in function
        logger.info("\n2. Validating schema (built-in)...")
        validate_schema(df)
        logger.info("   ✓ Schema validation passed")
        
        # Validate with Pandera
        logger.info("\n3. Validating with Pandera schema...")
        validated_df = RawUKONSSchema.validate(df)
        logger.info("   ✓ Pandera validation passed")
        
        # Check output files
        logger.info("\n4. Checking output files...")
        
        # Check raw snapshot
        raw_files = list(Path("data/raw/uk-retail-sales").rglob("*.csv"))
        if raw_files:
            latest_raw = max(raw_files, key=lambda p: p.stat().st_mtime)
            logger.info(f"   ✓ Raw snapshot: {latest_raw}")
            logger.info(f"     Size: {latest_raw.stat().st_size} bytes")
        
        # Check Parquet file
        parquet_path = Path("data/processed/raw_uk_ons.parquet")
        if parquet_path.exists():
            logger.info(f"   ✓ Parquet file: {parquet_path}")
            logger.info(f"     Size: {parquet_path.stat().st_size} bytes")
            
            # Read back and verify
            import pyarrow.parquet as pq
            table = pq.read_table(parquet_path)
            logger.info(f"     Rows: {table.num_rows}")
            logger.info(f"     Columns: {table.column_names}")
        
        # Display sample data
        logger.info("\n5. Sample data (first 5 rows):")
        logger.info("-" * 60)
        sample_cols = ["period", "value", "sa_flag", "series_id"]
        print(df[sample_cols].head().to_string(index=False))
        
        logger.info("\n" + "=" * 60)
        logger.info("✅ Demo completed successfully!")
        logger.info("=" * 60)
        
        return 0
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())