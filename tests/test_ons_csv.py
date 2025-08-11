"""
Unit tests for ONS CSV loader.

Tests header validation, date normalization, and schema compliance.
"""

import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from ingestion.ons_csv import (
    calculate_checksum,
    load_latest,
    normalize_period,
    parse_ons_csv,
    validate_schema,
)
from ingestion.schemas import RawUKONSSchema


class TestPeriodNormalization:
    """Test date normalization functions."""
    
    def test_normalize_period_valid(self):
        """Test valid period normalization."""
        assert normalize_period("2023 JAN") == "2023-01-01"
        assert normalize_period("2023 FEB") == "2023-02-01"
        assert normalize_period("2023 MAR") == "2023-03-01"
        assert normalize_period("2023 DEC") == "2023-12-01"
        assert normalize_period("2024 JAN") == "2024-01-01"
    
    def test_normalize_period_case_insensitive(self):
        """Test case insensitive month names."""
        assert normalize_period("2023 jan") == "2023-01-01"
        assert normalize_period("2023 Jan") == "2023-01-01"
        assert normalize_period("2023 JAN") == "2023-01-01"
    
    def test_normalize_period_invalid_format(self):
        """Test invalid period format raises error."""
        with pytest.raises(ValueError, match="Invalid period format"):
            normalize_period("2023")
        with pytest.raises(ValueError, match="Invalid period format"):
            normalize_period("JAN 2023")
        with pytest.raises(ValueError, match="Invalid period format"):
            normalize_period("2023-01")
    
    def test_normalize_period_invalid_month(self):
        """Test invalid month name raises error."""
        with pytest.raises(ValueError, match="Invalid month"):
            normalize_period("2023 JANUARY")
        with pytest.raises(ValueError, match="Invalid month"):
            normalize_period("2023 13")
        with pytest.raises(ValueError, match="Invalid month"):
            normalize_period("2023 XXX")


class TestCSVParsing:
    """Test CSV parsing functionality."""
    
    def test_parse_ons_csv_fixture(self):
        """Test parsing the fixture CSV file."""
        fixture_path = "tests/fixtures/ons_sample.csv"
        df = parse_ons_csv(fixture_path)
        
        # Check DataFrame structure
        assert not df.empty
        assert len(df) == 15  # 15 data rows in fixture
        
        # Check required columns exist
        required_cols = [
            "source_file", "series_id", "series_name", "period",
            "value", "sa_flag", "unit", "download_ts", "checksum"
        ]
        for col in required_cols:
            assert col in df.columns
        
        # Check data values
        assert df["series_id"].iloc[0] == "J5EK"
        assert df["sa_flag"].iloc[0] == "S"  # Seasonally adjusted
        assert df["period"].iloc[0] == "2023-01-01"
        assert df["value"].iloc[0] == 117.3
    
    def test_parse_ons_csv_seasonal_adjustment(self):
        """Test detection of seasonal adjustment flag."""
        # Create temp CSV with SA in title
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("Title,Retail Sales Index - Volume Seasonally Adjusted\n")
            f.write("CDID,TEST123\n")
            f.write("Release Date,2024-01-01\n")
            f.write("Time Period,Value\n")
            f.write("2023 JAN,100.0\n")
            temp_path = f.name
        
        try:
            df = parse_ons_csv(temp_path)
            assert df["sa_flag"].iloc[0] == "S"
        finally:
            os.unlink(temp_path)
        
        # Create temp CSV without SA in title
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("Title,Retail Sales Index - Volume Not Adjusted\n")
            f.write("CDID,TEST456\n")
            f.write("Release Date,2024-01-01\n")
            f.write("Time Period,Value\n")
            f.write("2023 JAN,100.0\n")
            temp_path = f.name
        
        try:
            df = parse_ons_csv(temp_path)
            assert df["sa_flag"].iloc[0] == "N"
        finally:
            os.unlink(temp_path)
    
    def test_parse_ons_csv_invalid_data(self):
        """Test handling of invalid data rows."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("Title,Test Data\n")
            f.write("CDID,TEST\n")
            f.write("Time Period,Value\n")
            f.write("2023 JAN,100.0\n")
            f.write("INVALID,not_a_number\n")  # Invalid row
            f.write("2023 FEB,101.0\n")
            temp_path = f.name
        
        try:
            df = parse_ons_csv(temp_path)
            # Should skip invalid row
            assert len(df) == 2
            assert df["period"].tolist() == ["2023-01-01", "2023-02-01"]
        finally:
            os.unlink(temp_path)


class TestSchemaValidation:
    """Test schema validation."""
    
    def test_validate_schema_valid(self):
        """Test validation of valid DataFrame."""
        df = pd.DataFrame({
            "source_file": ["test.csv"],
            "series_id": ["TEST123"],
            "series_name": ["Test Series"],
            "period": ["2023-01-01"],
            "value": [100.0],
            "sa_flag": ["S"],
            "unit": ["Index"],
            "category_code": [None],
            "category_name": ["Total"],
            "download_ts": ["2024-01-01T00:00:00"],
            "checksum": ["a" * 64]
        })
        
        assert validate_schema(df) is True
    
    def test_validate_schema_missing_columns(self):
        """Test validation fails with missing columns."""
        df = pd.DataFrame({
            "period": ["2023-01-01"],
            "value": [100.0]
        })
        
        with pytest.raises(ValueError, match="Missing required columns"):
            validate_schema(df)
    
    def test_validate_schema_invalid_sa_flag(self):
        """Test validation fails with invalid SA flag."""
        df = pd.DataFrame({
            "source_file": ["test.csv"],
            "series_id": ["TEST123"],
            "series_name": ["Test Series"],
            "period": ["2023-01-01"],
            "value": [100.0],
            "sa_flag": ["X"],  # Invalid
            "unit": ["Index"],
            "download_ts": ["2024-01-01T00:00:00"],
            "checksum": ["a" * 64]
        })
        
        with pytest.raises(ValueError, match="Invalid sa_flag values"):
            validate_schema(df)
    
    def test_validate_schema_duplicates(self):
        """Test validation fails with duplicate keys."""
        df = pd.DataFrame({
            "source_file": ["test.csv", "test.csv"],
            "series_id": ["TEST123", "TEST123"],
            "series_name": ["Test Series", "Test Series"],
            "period": ["2023-01-01", "2023-01-01"],  # Duplicate
            "value": [100.0, 101.0],
            "sa_flag": ["S", "S"],
            "unit": ["Index", "Index"],
            "download_ts": ["2024-01-01T00:00:00", "2024-01-01T00:00:00"],
            "checksum": ["a" * 64, "a" * 64]
        })
        
        with pytest.raises(ValueError, match="Duplicate"):
            validate_schema(df)


class TestPanderaSchema:
    """Test Pandera schema validation."""
    
    def test_pandera_schema_valid(self):
        """Test Pandera schema validates correct data."""
        df = pd.DataFrame({
            "source_file": ["test.csv"],
            "series_id": ["TEST123"],
            "series_name": ["Test Series"],
            "period": ["2023-01-01"],
            "value": [100.0],
            "sa_flag": ["S"],
            "unit": ["Index"],
            "category_code": [None],
            "category_name": ["Total"],
            "download_ts": ["2024-01-01T00:00:00"],
            "checksum": ["a" * 64]
        })
        
        # Should not raise
        validated = RawUKONSSchema.validate(df)
        assert validated is not None
    
    def test_pandera_schema_invalid_period(self):
        """Test Pandera schema rejects invalid period format."""
        df = pd.DataFrame({
            "source_file": ["test.csv"],
            "series_id": ["TEST123"],
            "series_name": ["Test Series"],
            "period": ["2023-01-15"],  # Not first day of month
            "value": [100.0],
            "sa_flag": ["S"],
            "unit": ["Index"],
            "category_code": [None],
            "category_name": ["Total"],
            "download_ts": ["2024-01-01T00:00:00"],
            "checksum": ["a" * 64]
        })
        
        with pytest.raises(pa.errors.SchemaError):
            RawUKONSSchema.validate(df)
    
    def test_pandera_schema_invalid_checksum(self):
        """Test Pandera schema rejects invalid checksum format."""
        df = pd.DataFrame({
            "source_file": ["test.csv"],
            "series_id": ["TEST123"],
            "series_name": ["Test Series"],
            "period": ["2023-01-01"],
            "value": [100.0],
            "sa_flag": ["S"],
            "unit": ["Index"],
            "category_code": [None],
            "category_name": ["Total"],
            "download_ts": ["2024-01-01T00:00:00"],
            "checksum": ["invalid"]  # Not SHA256 format
        })
        
        with pytest.raises(pa.errors.SchemaError):
            RawUKONSSchema.validate(df)


class TestChecksumCalculation:
    """Test checksum functionality."""
    
    def test_calculate_checksum(self):
        """Test SHA256 checksum calculation."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
            f.write("test content")
            temp_path = f.name
        
        try:
            checksum = calculate_checksum(temp_path)
            # SHA256 should be 64 hex characters
            assert len(checksum) == 64
            assert all(c in "0123456789abcdef" for c in checksum)
            
            # Same content should produce same checksum
            checksum2 = calculate_checksum(temp_path)
            assert checksum == checksum2
        finally:
            os.unlink(temp_path)