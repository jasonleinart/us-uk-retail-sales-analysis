"""
Time-Series Aware Data Splitting Module

Implements various time-series specific train/test splitting strategies that preserve
temporal ordering and avoid data leakage - critical for retail forecasting validation.

Key Features:
- Simple temporal splits
- Rolling-origin cross-validation
- Expanding window validation  
- Blocked cross-validation for seasonal data
- Gap-based splitting to simulate real forecasting scenarios

Based on retail data characteristics:
- Monthly frequency data
- Limited history (15-18 months)
- Strong seasonal patterns
- Cross-country relationships

Author: AI Business Intelligence Assistant
Date: 2025-08-11
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Iterator, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from pathlib import Path
from abc import ABC, abstractmethod

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class SplitConfig:
    """Configuration for time-series splitting."""
    test_size: Optional[Union[int, float]] = None  # Number of periods or fraction
    train_size: Optional[Union[int, float]] = None  # Number of periods or fraction
    gap: int = 0  # Gap between train and test (realistic forecasting delay)
    min_train_size: int = 12  # Minimum training periods (seasonal coverage)
    step_size: int = 1  # Step size for rolling splits
    max_splits: Optional[int] = None  # Maximum number of splits


@dataclass
class DataSplit:
    """Container for a single train/test split."""
    split_id: int
    train_data: pd.Series
    test_data: pd.Series
    train_start: pd.Timestamp
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp
    gap_periods: int = 0
    
    def __post_init__(self):
        """Validate the split."""
        if self.train_data.empty:
            raise ValueError("Training data cannot be empty")
        if self.test_data.empty:
            raise ValueError("Test data cannot be empty")
        if self.train_end >= self.test_start and self.gap_periods == 0:
            raise ValueError("Train and test periods overlap without gap")


class BaseSplitter(ABC):
    """Abstract base class for time-series splitters."""
    
    def __init__(self, config: SplitConfig):
        self.config = config
        
    @abstractmethod
    def split(self, data: pd.Series) -> List[DataSplit]:
        """Generate train/test splits."""
        pass
    
    def validate_data(self, data: pd.Series) -> None:
        """Validate input data for splitting."""
        if data.empty:
            raise ValueError("Data cannot be empty")
        
        if not isinstance(data.index, pd.DatetimeIndex):
            raise ValueError("Data must have DatetimeIndex")
        
        if len(data) < self.config.min_train_size + 1:
            raise ValueError(f"Data too short. Need at least {self.config.min_train_size + 1} periods")
        
        # Check for temporal ordering
        if not data.index.is_monotonic_increasing:
            raise ValueError("Data index must be sorted in ascending order")
    
    def _calculate_sizes(self, data_length: int) -> Tuple[int, int]:
        """Calculate train and test sizes."""
        if self.config.train_size is not None:
            if isinstance(self.config.train_size, float):
                train_size = int(data_length * self.config.train_size)
            else:
                train_size = self.config.train_size
        else:
            train_size = data_length - (self.config.test_size or 6)
        
        if self.config.test_size is not None:
            if isinstance(self.config.test_size, float):
                test_size = int(data_length * self.config.test_size)
            else:
                test_size = self.config.test_size
        else:
            test_size = data_length - train_size
        
        return max(train_size, self.config.min_train_size), test_size


class SimpleSplitter(BaseSplitter):
    """
    Simple temporal train/test split.
    
    Splits data into one training set and one test set, respecting temporal order.
    Suitable for final model evaluation or when data is very limited.
    """
    
    def split(self, data: pd.Series) -> List[DataSplit]:
        """Create a single temporal split."""
        self.validate_data(data)
        
        train_size, test_size = self._calculate_sizes(len(data))
        
        # Account for gap
        total_needed = train_size + test_size + self.config.gap
        if total_needed > len(data):
            # Reduce test size to fit
            test_size = len(data) - train_size - self.config.gap
            if test_size < 1:
                raise ValueError("Data too short for requested split with gap")
        
        # Create split indices
        train_end_idx = train_size
        test_start_idx = train_end_idx + self.config.gap
        test_end_idx = test_start_idx + test_size
        
        # Extract data
        train_data = data.iloc[:train_end_idx]
        test_data = data.iloc[test_start_idx:test_end_idx]
        
        split = DataSplit(
            split_id=0,
            train_data=train_data,
            test_data=test_data,
            train_start=train_data.index[0],
            train_end=train_data.index[-1],
            test_start=test_data.index[0],
            test_end=test_data.index[-1],
            gap_periods=self.config.gap
        )
        
        logger.info(f"Simple split: Train {len(train_data)} periods, Test {len(test_data)} periods, Gap {self.config.gap}")
        
        return [split]


class RollingOriginSplitter(BaseSplitter):
    """
    Rolling-origin cross-validation splitter.
    
    Creates multiple splits with expanding training windows and fixed test size.
    Each split uses all available data up to the origin point for training.
    
    Ideal for:
    - Model selection and hyperparameter tuning
    - Assessing model stability across different time periods
    - Simulating real-world forecasting scenarios
    """
    
    def split(self, data: pd.Series) -> List[DataSplit]:
        """Create rolling-origin splits."""
        self.validate_data(data)
        
        splits = []
        test_size = self.config.test_size or 6  # Default 6-month test
        if isinstance(test_size, float):
            test_size = max(1, int(len(data) * test_size))
        
        # Start from minimum training size
        start_idx = self.config.min_train_size
        max_start = len(data) - test_size - self.config.gap
        
        if start_idx >= max_start:
            raise ValueError("Data too short for rolling origin splits")
        
        split_id = 0
        current_idx = start_idx
        
        while current_idx <= max_start:
            # Training data: from start to current origin
            train_data = data.iloc[:current_idx]
            
            # Test data: after gap from training end
            test_start_idx = current_idx + self.config.gap
            test_end_idx = min(test_start_idx + test_size, len(data))
            test_data = data.iloc[test_start_idx:test_end_idx]
            
            # Only create split if test data has desired size
            if len(test_data) == test_size:
                split = DataSplit(
                    split_id=split_id,
                    train_data=train_data,
                    test_data=test_data,
                    train_start=train_data.index[0],
                    train_end=train_data.index[-1],
                    test_start=test_data.index[0],
                    test_end=test_data.index[-1],
                    gap_periods=self.config.gap
                )
                splits.append(split)
                split_id += 1
            
            # Check if we've reached max splits
            if self.config.max_splits and len(splits) >= self.config.max_splits:
                break
            
            current_idx += self.config.step_size
        
        if not splits:
            raise ValueError("Could not create any valid splits with current configuration")
        
        logger.info(f"Rolling origin: {len(splits)} splits, test size {test_size}, gap {self.config.gap}")
        
        return splits


class BlockedCrossValidation(BaseSplitter):
    """
    Blocked cross-validation for seasonal time series.
    
    Creates multiple non-overlapping blocks for training/testing while
    maintaining temporal structure. Suitable for seasonal data where
    we want to test across different seasons.
    """
    
    def __init__(self, config: SplitConfig, n_blocks: int = 3):
        super().__init__(config)
        self.n_blocks = n_blocks
    
    def split(self, data: pd.Series) -> List[DataSplit]:
        """Create blocked cross-validation splits."""
        self.validate_data(data)
        
        if len(data) < self.n_blocks * (self.config.min_train_size + 1):
            raise ValueError(f"Data too short for {self.n_blocks} blocks")
        
        splits = []
        block_size = len(data) // self.n_blocks
        
        for block_id in range(self.n_blocks):
            # Use all blocks except current one for training
            train_indices = []
            test_start = block_id * block_size
            test_end = min((block_id + 1) * block_size, len(data))
            
            # Training data: all other blocks
            for other_block in range(self.n_blocks):
                if other_block != block_id:
                    other_start = other_block * block_size
                    other_end = min((other_block + 1) * block_size, len(data))
                    train_indices.extend(range(other_start, other_end))
            
            # Sort training indices to maintain temporal order within training
            train_indices.sort()
            
            if len(train_indices) < self.config.min_train_size:
                continue
            
            train_data = data.iloc[train_indices]
            test_data = data.iloc[test_start:test_end]
            
            # Note: This creates a non-contiguous training set
            # which may not be suitable for all models
            split = DataSplit(
                split_id=block_id,
                train_data=train_data,
                test_data=test_data,
                train_start=train_data.index[0],
                train_end=train_data.index[-1],
                test_start=test_data.index[0],
                test_end=test_data.index[-1],
                gap_periods=0
            )
            splits.append(split)
        
        logger.info(f"Blocked CV: {len(splits)} blocks created")
        
        return splits


class WalkForwardSplitter(BaseSplitter):
    """
    Walk-forward optimization splitter.
    
    Similar to rolling origin but with fixed training window size.
    Simulates a sliding window approach where we retrain regularly
    with a consistent amount of historical data.
    """
    
    def split(self, data: pd.Series) -> List[DataSplit]:
        """Create walk-forward splits."""
        self.validate_data(data)
        
        train_size = self.config.train_size or self.config.min_train_size
        if isinstance(train_size, float):
            train_size = int(len(data) * train_size)
        
        test_size = self.config.test_size or 1
        if isinstance(test_size, float):
            test_size = max(1, int(len(data) * test_size))
        
        splits = []
        split_id = 0
        
        # Start position for training window
        max_start = len(data) - train_size - test_size - self.config.gap
        
        for start_idx in range(0, max_start + 1, self.config.step_size):
            # Fixed-size training window
            train_end_idx = start_idx + train_size
            train_data = data.iloc[start_idx:train_end_idx]
            
            # Test data after gap
            test_start_idx = train_end_idx + self.config.gap
            test_end_idx = test_start_idx + test_size
            
            if test_end_idx <= len(data):
                test_data = data.iloc[test_start_idx:test_end_idx]
                
                split = DataSplit(
                    split_id=split_id,
                    train_data=train_data,
                    test_data=test_data,
                    train_start=train_data.index[0],
                    train_end=train_data.index[-1],
                    test_start=test_data.index[0],
                    test_end=test_data.index[-1],
                    gap_periods=self.config.gap
                )
                splits.append(split)
                split_id += 1
            
            if self.config.max_splits and len(splits) >= self.config.max_splits:
                break
        
        logger.info(f"Walk-forward: {len(splits)} splits, train size {train_size}, test size {test_size}")
        
        return splits


class SeasonalSplitter(BaseSplitter):
    """
    Seasonal-aware splitter for retail data.
    
    Creates splits that respect seasonal patterns by ensuring
    training data includes complete seasonal cycles.
    """
    
    def __init__(self, config: SplitConfig, seasonal_period: int = 12):
        super().__init__(config)
        self.seasonal_period = seasonal_period
    
    def split(self, data: pd.Series) -> List[DataSplit]:
        """Create seasonal-aware splits."""
        self.validate_data(data)
        
        # Ensure minimum training size covers full seasonal cycles
        min_train_seasons = max(1, self.config.min_train_size // self.seasonal_period)
        min_train_size = min_train_seasons * self.seasonal_period
        
        if len(data) < min_train_size + self.seasonal_period:
            raise ValueError(f"Data too short for seasonal splitting. Need at least {min_train_size + self.seasonal_period} periods")
        
        splits = []
        test_size = self.config.test_size or self.seasonal_period
        if isinstance(test_size, float):
            test_size = max(1, int(len(data) * test_size))
        
        # Start from complete seasonal cycles
        start_idx = min_train_size
        max_start = len(data) - test_size - self.config.gap
        
        split_id = 0
        current_idx = start_idx
        
        while current_idx <= max_start:
            # Ensure training data ends at complete seasonal boundary if possible
            train_periods = current_idx
            remainder = train_periods % self.seasonal_period
            
            if remainder > self.seasonal_period // 2:
                # Round up to next seasonal boundary
                train_periods = train_periods + (self.seasonal_period - remainder)
            
            if train_periods > current_idx:
                train_periods = current_idx  # Don't exceed available data
            
            train_data = data.iloc[:train_periods]
            
            # Test data after gap
            test_start_idx = train_periods + self.config.gap
            test_end_idx = min(test_start_idx + test_size, len(data))
            
            if test_end_idx <= len(data):
                test_data = data.iloc[test_start_idx:test_end_idx]
                
                if len(test_data) >= test_size:
                    split = DataSplit(
                        split_id=split_id,
                        train_data=train_data,
                        test_data=test_data,
                        train_start=train_data.index[0],
                        train_end=train_data.index[-1],
                        test_start=test_data.index[0],
                        test_end=test_data.index[-1],
                        gap_periods=self.config.gap
                    )
                    splits.append(split)
                    split_id += 1
            
            if self.config.max_splits and len(splits) >= self.config.max_splits:
                break
            
            current_idx += max(1, self.seasonal_period // 4)  # Step by quarter season
        
        logger.info(f"Seasonal splits: {len(splits)} splits, seasonal period {self.seasonal_period}")
        
        return splits


class SplitterFactory:
    """Factory for creating time-series splitters."""
    
    @staticmethod
    def create_splitter(
        splitter_type: str, 
        config: SplitConfig,
        **kwargs
    ) -> BaseSplitter:
        """
        Create a splitter instance.
        
        Args:
            splitter_type: Type of splitter
            config: Split configuration
            **kwargs: Additional parameters for specific splitters
        
        Returns:
            Splitter instance
        """
        splitters = {
            'simple': SimpleSplitter,
            'rolling_origin': RollingOriginSplitter,
            'blocked_cv': BlockedCrossValidation,
            'walk_forward': WalkForwardSplitter,
            'seasonal': SeasonalSplitter
        }
        
        if splitter_type not in splitters:
            raise ValueError(f"Unknown splitter type: {splitter_type}")
        
        splitter_class = splitters[splitter_type]
        
        # Pass additional kwargs to specific splitters
        if splitter_type == 'blocked_cv':
            return splitter_class(config, n_blocks=kwargs.get('n_blocks', 3))
        elif splitter_type == 'seasonal':
            return splitter_class(config, seasonal_period=kwargs.get('seasonal_period', 12))
        else:
            return splitter_class(config)


def create_multi_series_splits(
    data_dict: Dict[str, pd.Series],
    splitter_type: str = 'rolling_origin',
    config: Optional[SplitConfig] = None,
    **kwargs
) -> Dict[str, List[DataSplit]]:
    """
    Create splits for multiple time series with aligned dates.
    
    Useful for cross-country analysis where we want to ensure
    UK and US splits cover the same time periods.
    
    Args:
        data_dict: Dictionary of {series_name: series_data}
        splitter_type: Type of splitter to use
        config: Split configuration
        **kwargs: Additional splitter parameters
    
    Returns:
        Dictionary of splits for each series
    """
    if config is None:
        config = SplitConfig()
    
    if not data_dict:
        raise ValueError("No data provided")
    
    # Find common date range across all series
    all_dates = None
    for series_name, series_data in data_dict.items():
        if all_dates is None:
            all_dates = set(series_data.index)
        else:
            all_dates = all_dates.intersection(set(series_data.index))
    
    if not all_dates:
        raise ValueError("No common dates found across series")
    
    common_dates = sorted(all_dates)
    logger.info(f"Common date range: {common_dates[0]} to {common_dates[-1]} ({len(common_dates)} periods)")
    
    # Create splitter
    splitter = SplitterFactory.create_splitter(splitter_type, config, **kwargs)
    
    # Create splits for each series using common dates
    all_splits = {}
    
    for series_name, series_data in data_dict.items():
        # Filter to common dates
        aligned_data = series_data.loc[common_dates]
        
        try:
            splits = splitter.split(aligned_data)
            all_splits[series_name] = splits
            logger.info(f"Created {len(splits)} splits for {series_name}")
        except Exception as e:
            logger.error(f"Failed to create splits for {series_name}: {str(e)}")
            continue
    
    return all_splits


def analyze_split_characteristics(splits: List[DataSplit]) -> Dict:
    """
    Analyze characteristics of train/test splits.
    
    Provides insights into split quality and temporal coverage.
    """
    if not splits:
        return {}
    
    analysis = {
        'n_splits': len(splits),
        'train_sizes': [len(split.train_data) for split in splits],
        'test_sizes': [len(split.test_data) for split in splits],
        'gaps': [split.gap_periods for split in splits],
        'temporal_coverage': {
            'overall_start': min(split.train_start for split in splits),
            'overall_end': max(split.test_end for split in splits),
            'train_start_range': (
                min(split.train_start for split in splits),
                max(split.train_start for split in splits)
            ),
            'test_end_range': (
                min(split.test_end for split in splits),
                max(split.test_end for split in splits)
            )
        },
        'statistics': {
            'mean_train_size': np.mean([len(split.train_data) for split in splits]),
            'std_train_size': np.std([len(split.train_data) for split in splits]),
            'mean_test_size': np.mean([len(split.test_data) for split in splits]),
            'std_test_size': np.std([len(split.test_data) for split in splits])
        }
    }
    
    return analysis


def save_splits_metadata(
    splits: List[DataSplit],
    series_name: str,
    save_path: str
) -> None:
    """Save split metadata for reproducibility."""
    
    metadata = {
        'series_name': series_name,
        'timestamp': datetime.now().isoformat(),
        'n_splits': len(splits),
        'splits': []
    }
    
    for split in splits:
        split_info = {
            'split_id': split.split_id,
            'train_start': split.train_start.isoformat(),
            'train_end': split.train_end.isoformat(),
            'test_start': split.test_start.isoformat(),
            'test_end': split.test_end.isoformat(),
            'train_size': len(split.train_data),
            'test_size': len(split.test_data),
            'gap_periods': split.gap_periods
        }
        metadata['splits'].append(split_info)
    
    # Add analysis
    metadata['analysis'] = analyze_split_characteristics(splits)
    
    # Save metadata
    import json
    with open(save_path, 'w') as f:
        json.dump(metadata, f, indent=2, default=str)
    
    logger.info(f"Split metadata saved to {save_path}")


# Export key classes and functions
__all__ = [
    'SplitConfig',
    'DataSplit',
    'BaseSplitter',
    'SimpleSplitter',
    'RollingOriginSplitter',
    'BlockedCrossValidation',
    'WalkForwardSplitter',
    'SeasonalSplitter',
    'SplitterFactory',
    'create_multi_series_splits',
    'analyze_split_characteristics',
    'save_splits_metadata'
]