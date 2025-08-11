#!/usr/bin/env python3
"""
Build Processed Data Script

Orchestrates the data processing pipeline: clean → harmonize → features.
"""

import sys
import logging
import yaml
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from processing.harmonize import harmonize_retail_data

def setup_logging(config: dict) -> None:
    """Setup logging configuration."""
    log_level = config.get('logging', {}).get('level', 'INFO')
    
    # Create logs directory if it doesn't exist
    logs_dir = project_root / "logs"
    logs_dir.mkdir(exist_ok=True)
    
    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(f'{project_root}/logs/processing.log', mode='a')
        ]
    )

def main():
    """Main processing pipeline."""
    config_path = project_root / "configs" / "config.yaml"
    logger = logging.getLogger(__name__)
    
    try:
        # Load configuration
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Setup logging
        setup_logging(config)
        
        logger.info("Starting data processing pipeline...")
        
        # Run harmonization
        logger.info("Step 1: Harmonizing UK and US retail data...")
        harmonize_retail_data(str(config_path))
        
        logger.info("Data processing pipeline completed successfully!")
        
    except Exception as e:
        print(f"Pipeline failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()