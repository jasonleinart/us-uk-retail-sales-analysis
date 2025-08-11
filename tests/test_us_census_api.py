"""
Unit tests for US Census API loader.

Tests API response parsing, retry logic, and schema compliance.
"""

import json
import os
from pathlib import Path
from unittest.mock import MagicMock, patch, Mock

import pandas as pd
import pytest
import requests

from ingestion.us_census_api import (
    fetch,
    get_api_key,
    normalize_period_census,
    parse_mrts_response,
    validate_schema,
    create_session,
)


class TestPeriodNormalization:
    """Test Census date normalization."""
    
    def test_normalize_period_valid(self):
        """Test valid period normalization."""
        assert normalize_period_census("2023-01") == "2023-01-01"
        assert normalize_period_census("2023-12") == "2023-12-01"
        assert normalize_period_census("202301") == "2023-01-01"
        assert normalize_period_census("202312") == "2023-12-01"
        assert normalize_period_census("2023M01") == "2023-01-01"
        assert normalize_period_census("2023-01-01") == "2023-01-01"
    
    def test_normalize_period_invalid(self):
        """Test invalid period format raises error."""
        with pytest.raises(ValueError):
            normalize_period_census("2023")
        with pytest.raises(ValueError):
            normalize_period_census("23-01")
        with pytest.raises(ValueError):
            normalize_period_census("invalid")


class TestAPIKey:
    """Test API key handling."""
    
    def test_get_api_key_from_env(self):
        """Test getting API key from environment."""
        with patch.dict(os.environ, {"CENSUS_API_KEY": "test_key_123"}):
            assert get_api_key() == "test_key_123"
    
    def test_get_api_key_missing(self):
        """Test error when API key is missing."""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="CENSUS_API_KEY not found"):
                get_api_key()


class TestResponseParsing:
    """Test API response parsing."""
    
    def test_parse_mrts_response_valid(self):
        """Test parsing valid API response."""
        response_data = {
            "data": [
                ["time_slot_id", "cell_value", "seasonally_adj"],
                ["2023-01", "500000", "yes"],
                ["2023-02", "510000", "yes"],
                ["2023-03", "520000", "yes"]
            ],
            "params": {"test": "params"}
        }
        
        df = parse_mrts_response(response_data)
        
        assert len(df) == 3
        assert df["period"].tolist() == ["2023-01-01", "2023-02-01", "2023-03-01"]
        assert df["value"].tolist() == [500000.0, 510000.0, 520000.0]
        assert all(df["sa_flag"] == "S")
        assert all(df["series_id"] == "MRTS_44X72_SM")
    
    def test_parse_mrts_response_with_nulls(self):
        """Test parsing response with null values."""
        response_data = {
            "data": [
                ["time_slot_id", "cell_value", "seasonally_adj"],
                ["2023-01", "500000", "yes"],
                ["2023-02", "null", "yes"],  # Null value
                ["2023-03", "520000", "yes"]
            ],
            "params": {}
        }
        
        df = parse_mrts_response(response_data)
        
        # Should skip null value row
        assert len(df) == 2
        assert df["period"].tolist() == ["2023-01-01", "2023-03-01"]
    
    def test_parse_mrts_response_no_data(self):
        """Test error on empty response."""
        response_data = {
            "data": [],
            "params": {}
        }
        
        with pytest.raises(ValueError, match="No data in API response"):
            parse_mrts_response(response_data)
    
    def test_parse_mrts_response_sa_flag(self):
        """Test seasonal adjustment flag parsing."""
        response_data = {
            "data": [
                ["time_slot_id", "cell_value", "seasonally_adj"],
                ["2023-01", "500000", "yes"],
                ["2023-02", "510000", "no"],
                ["2023-03", "520000", "true"],
                ["2023-04", "530000", "false"]
            ],
            "params": {}
        }
        
        df = parse_mrts_response(response_data)
        
        assert df["sa_flag"].tolist() == ["S", "N", "S", "N"]


class TestSchemaValidation:
    """Test schema validation."""
    
    def test_validate_schema_valid(self):
        """Test validation of valid DataFrame."""
        df = pd.DataFrame({
            "source_file": ["api"],
            "series_id": ["MRTS"],
            "series_name": ["Test"],
            "period": ["2023-01-01"],
            "value": [100.0],
            "sa_flag": ["S"],
            "unit": ["USD"],
            "category_code": ["44X72"],
            "category_name": ["Retail"],
            "download_ts": ["2024-01-01T00:00:00"],
            "api_params": ["{}"],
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
            "source_file": ["api"],
            "series_id": ["MRTS"],
            "series_name": ["Test"],
            "period": ["2023-01-01"],
            "value": [100.0],
            "sa_flag": ["X"],  # Invalid
            "unit": ["USD"],
            "download_ts": ["2024-01-01T00:00:00"],
            "api_params": ["{}"],
            "checksum": ["a" * 64]
        })
        
        with pytest.raises(ValueError, match="Invalid sa_flag values"):
            validate_schema(df)


class TestRetryLogic:
    """Test retry and error handling."""
    
    def test_create_session_with_retries(self):
        """Test session creation with retry configuration."""
        session = create_session(max_retries=5, backoff_factor=2.0)
        
        # Check that adapters are configured
        assert "http://" in session.adapters
        assert "https://" in session.adapters
        
        # Check retry configuration
        adapter = session.adapters["https://"]
        assert adapter.max_retries.total == 5
        assert adapter.max_retries.backoff_factor == 2.0


class TestMockData:
    """Test with mock/fixture data."""
    
    def test_fetch_with_mock_data(self):
        """Test fetching with mock data."""
        config = {
            "sources": {
                "census": {
                    "api_base": "mock://api"
                }
            },
            "io": {
                "raw_dir": "./data/raw",
                "processed_dir": "./data/processed"
            },
            "network": {
                "max_retries": 3,
                "backoff_min": 1.0,
                "timeout_s": 30
            }
        }
        
        # Ensure fixture exists
        fixture_path = Path("tests/fixtures/census_sample.json")
        assert fixture_path.exists()
        
        # Fetch with mock data
        df = fetch(config, use_mock=True)
        
        assert len(df) > 0
        assert "period" in df.columns
        assert "value" in df.columns
        assert "sa_flag" in df.columns
    
    @patch("ingestion.us_census_api.requests.Session.get")
    def test_fetch_with_mocked_api(self, mock_get):
        """Test fetching with mocked API response."""
        # Mock API response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            ["time_slot_id", "cell_value", "seasonally_adj"],
            ["2023-01", "500000", "yes"],
            ["2023-02", "510000", "yes"]
        ]
        mock_response.url = "https://api.census.gov/test"
        mock_get.return_value = mock_response
        
        config = {
            "sources": {
                "census": {
                    "api_base": "https://api.census.gov/test"
                }
            },
            "io": {
                "raw_dir": "./data/raw",
                "processed_dir": "./data/processed"
            },
            "network": {
                "max_retries": 3,
                "backoff_min": 1.0,
                "timeout_s": 30
            }
        }
        
        with patch.dict(os.environ, {"CENSUS_API_KEY": "test_key"}):
            df = fetch(config, use_mock=False)
        
        assert len(df) == 2
        assert df["period"].tolist() == ["2023-01-01", "2023-02-01"]
        assert df["value"].tolist() == [500000.0, 510000.0]