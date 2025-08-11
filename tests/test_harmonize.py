"""
Unit tests for data harmonization module.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, date
import tempfile
import json
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from processing.harmonize import RetailDataHarmonizer


class TestRetailDataHarmonizer:
    """Test cases for RetailDataHarmonizer class."""
    
    @pytest.fixture
    def sample_config(self):
        """Sample configuration for testing."""
        return {
            'processing': {
                'sa_preference': 'S',
                'rebase_period': '2019-01',
                'rolling_windows': [3, 6, 12],
                'keep_nsa_fallback': True
            }
        }
    
    @pytest.fixture
    def sample_uk_data(self):
        """Sample UK ONS data for testing."""
        return pd.DataFrame({
            'source_file': ['sample.csv'] * 6,
            'series_id': ['J5EK'] * 6,
            'series_name': ['Retail Sales Index - Volume Seasonally Adjusted'] * 6,
            'period': ['2023-01-01', '2023-02-01', '2023-03-01', '2019-01-01', '2019-02-01', '2019-03-01'],
            'value': [105.0, 106.0, 104.0, 100.0, 101.0, 102.0],
            'sa_flag': ['S'] * 6,
            'unit': ['Index=2019=100'] * 6,
            'category_code': ['TOTAL'] * 6,
            'category_name': ['Total Retail'] * 6,
            'download_ts': [datetime.now()] * 6,
            'checksum': ['abc123'] * 6
        })
    
    @pytest.fixture
    def sample_us_data(self):
        """Sample US Census data for testing."""
        return pd.DataFrame({
            'source_file': ['census_api_response'] * 6,
            'series_id': ['MRTS_44X72_SM'] * 6,
            'series_name': ['US Monthly Retail Trade - Total'] * 6,
            'period': ['2023-01-01', '2023-02-01', '2023-03-01', '2019-01-01', '2019-02-01', '2019-03-01'],
            'value': [680000.0, 685000.0, 675000.0, 650000.0, 655000.0, 660000.0],
            'sa_flag': ['S'] * 6,
            'unit': ['USD_millions'] * 6,
            'category_code': ['44X72'] * 6,
            'category_name': ['Retail & Food Services'] * 6,
            'download_ts': [datetime.now()] * 6,
            'api_params': ['{}'] * 6,
            'checksum': ['def456'] * 6
        })
    
    @pytest.fixture
    def harmonizer(self, sample_config):
        """Harmonizer instance for testing."""
        return RetailDataHarmonizer(sample_config)
    
    def test_standardize_dates(self, harmonizer, sample_uk_data):
        """Test date standardization."""
        result = harmonizer.standardize_dates(sample_uk_data)
        
        # Check that all dates are converted to date objects
        assert all(isinstance(d, date) for d in result['period'])
        
        # Check that day is always 1st of month
        assert all(d.day == 1 for d in result['period'])
    
    def test_determine_series_kind(self, harmonizer):
        """Test series kind determination."""
        # UK volume index
        assert harmonizer.determine_series_kind('J5EK', 'Volume Seasonally Adjusted', 'Index=2019=100', 'UK') == 'volume_index'
        
        # UK value index  
        assert harmonizer.determine_series_kind('J5EL', 'Value Seasonally Adjusted', 'Index=2019=100', 'UK') == 'value_index'
        
        # US sales value
        assert harmonizer.determine_series_kind('MRTS_44X72_SM', 'Monthly Sales', 'USD_millions', 'US') == 'sales_value'
    
    def test_apply_seasonal_adjustment_preference(self, harmonizer):
        """Test seasonal adjustment filtering."""
        # Test data with both S and N flags
        test_data = pd.DataFrame({
            'sa_flag': ['S', 'S', 'N', 'N'],
            'value': [100, 101, 102, 103]
        })
        
        # Should return only S flag data
        result = harmonizer.apply_seasonal_adjustment_preference(test_data)
        assert len(result) == 2
        assert all(result['sa_flag'] == 'S')
    
    def test_calculate_derived_metrics(self, harmonizer, sample_uk_data):
        """Test derived metrics calculation."""
        # Prepare test data
        test_data = sample_uk_data.copy()
        test_data['country'] = 'UK'
        test_data['series_kind'] = 'volume_index'
        test_data = harmonizer.standardize_dates(test_data)
        test_data = test_data.rename(columns={'value': 'value_native'})
        
        result = harmonizer.calculate_derived_metrics(test_data)
        
        # Check that derived columns exist
        derived_cols = ['value_rebased', 'mom_pct', 'yoy_pct', 'rolling_3m', 'rolling_6m', 'rolling_12m']
        for col in derived_cols:
            assert col in result.columns
        
        # Check rebasing (should have 100 at rebase period)
        rebase_mask = result['period'] == date(2019, 1, 1)
        if rebase_mask.any():
            assert abs(result.loc[rebase_mask, 'value_rebased'].iloc[0] - 100.0) < 0.1
    
    def test_process_country_data(self, harmonizer, sample_uk_data):
        """Test country-specific data processing."""
        result = harmonizer._process_country_data(sample_uk_data, 'UK')
        
        # Check that country column is added
        assert 'country' in result.columns
        assert all(result['country'] == 'UK')
        
        # Check that series_kind is determined
        assert 'series_kind' in result.columns
        
        # Check column renaming
        assert 'value_native' in result.columns
        assert 'source_series_id' in result.columns
        assert 'source_name' in result.columns
    
    def test_validate_output(self, harmonizer):
        """Test output validation."""
        # Valid test data
        valid_data = pd.DataFrame({
            'country': ['UK', 'US'],
            'period': [date(2023, 1, 1), date(2023, 1, 1)],
            'series_kind': ['volume_index', 'sales_value'],
            'sa_flag': ['S', 'S'],
            'unit': ['Index=2019=100', 'USD_millions'],
            'value_native': [100.0, 680000.0],
            'source_series_id': ['J5EK', 'MRTS_44X72_SM'],
            'build_ts': [datetime.now(), datetime.now()]
        })
        
        assert harmonizer.validate_output(valid_data) == True
        
        # Invalid data - missing required column
        invalid_data = valid_data.drop('country', axis=1)
        assert harmonizer.validate_output(invalid_data) == False
        
        # Invalid data - bad country value
        invalid_data2 = valid_data.copy()
        invalid_data2['country'] = ['INVALID', 'US']
        assert harmonizer.validate_output(invalid_data2) == False
    
    def test_harmonize_datasets(self, harmonizer, sample_uk_data, sample_us_data):
        """Test full harmonization process."""
        result = harmonizer.harmonize_datasets(sample_uk_data, sample_us_data)
        
        # Check output structure
        assert isinstance(result, pd.DataFrame)
        assert len(result) > 0
        
        # Check required columns exist
        required_cols = ['country', 'period', 'series_kind', 'sa_flag', 'value_native']
        for col in required_cols:
            assert col in result.columns
        
        # Check data types
        assert result['country'].dtype == 'object'
        assert result['value_native'].dtype in ['float64', 'int64']
        assert result['build_ts'].dtype.name.startswith('datetime64')
        
        # Check countries present
        countries = set(result['country'].unique())
        assert 'UK' in countries
        assert 'US' in countries
    
    def test_save_harmonized_data(self, harmonizer, tmp_path):
        """Test data saving functionality."""
        # Sample data
        test_data = pd.DataFrame({
            'country': ['UK', 'US'],
            'period': [date(2023, 1, 1), date(2023, 1, 1)],
            'series_kind': ['volume_index', 'sales_value'],
            'sa_flag': ['S', 'S'],
            'value_native': [100.0, 680000.0],
            'build_ts': [pd.Timestamp.utcnow(), pd.Timestamp.utcnow()]
        })
        
        # Save to temp directory
        output_path = tmp_path / "test_harmonized.parquet"
        harmonizer.save_harmonized_data(test_data, str(output_path))
        
        # Check files were created
        assert output_path.exists()
        
        summary_path = str(output_path).replace('.parquet', '_summary.json')
        summary_path = Path(summary_path)
        assert summary_path.exists()
        
        # Check summary content
        with open(summary_path, 'r') as f:
            summary = json.load(f)
        
        assert 'total_rows' in summary
        assert summary['total_rows'] == 2
        assert 'countries' in summary
        assert 'UK' in summary['countries']
        assert 'US' in summary['countries']


class TestIntegration:
    """Integration tests for the harmonization pipeline."""
    
    def test_end_to_end_harmonization(self, tmp_path):
        """Test complete harmonization pipeline."""
        # Create test config
        config = {
            'processing': {
                'sa_preference': 'S',
                'rebase_period': '2019-01',
                'rolling_windows': [3, 6],
                'keep_nsa_fallback': True
            },
            'io': {
                'data_dir': str(tmp_path),
                'processed_dir': str(tmp_path / 'processed')
            }
        }
        
        # Create test data files
        processed_dir = tmp_path / 'processed'
        processed_dir.mkdir()
        
        # UK test data
        uk_data = pd.DataFrame({
            'source_file': ['sample.csv'] * 4,
            'series_id': ['J5EK'] * 4,
            'series_name': ['Retail Sales Index - Volume Seasonally Adjusted'] * 4,
            'period': ['2023-01-01', '2023-02-01', '2019-01-01', '2019-02-01'],
            'value': [105.0, 106.0, 100.0, 101.0],
            'sa_flag': ['S'] * 4,
            'unit': ['Index=2019=100'] * 4,
            'category_code': ['TOTAL'] * 4,
            'category_name': ['Total Retail'] * 4,
            'download_ts': [datetime.now()] * 4,
            'checksum': ['abc123'] * 4
        })
        uk_data.to_json(processed_dir / 'raw_uk_ons.json', orient='records')
        
        # US test data
        us_data = pd.DataFrame({
            'source_file': ['census_api_response'] * 4,
            'series_id': ['MRTS_44X72_SM'] * 4,
            'series_name': ['US Monthly Retail Trade - Total'] * 4,
            'period': ['2023-01-01', '2023-02-01', '2019-01-01', '2019-02-01'],
            'value': [680000.0, 685000.0, 650000.0, 655000.0],
            'sa_flag': ['S'] * 4,
            'unit': ['USD_millions'] * 4,
            'category_code': ['44X72'] * 4,
            'category_name': ['Retail & Food Services'] * 4,
            'download_ts': [datetime.now()] * 4,
            'api_params': ['{}'] * 4,
            'checksum': ['def456'] * 4
        })
        us_data.to_json(processed_dir / 'raw_us_mrts.json', orient='records')
        
        # Run harmonization
        harmonizer = RetailDataHarmonizer(config)
        uk_df, us_df = harmonizer.load_raw_data(str(tmp_path))
        result = harmonizer.harmonize_datasets(uk_df, us_df)
        
        # Validate results
        assert len(result) > 0
        assert harmonizer.validate_output(result)
        
        # Check that both countries are present
        countries = set(result['country'].unique())
        assert 'UK' in countries
        assert 'US' in countries


if __name__ == "__main__":
    pytest.main([__file__])