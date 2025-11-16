"""
Unit tests for market data ingestor logic.
"""
import pytest
from logic import normalize_market_data, validate_schema


def test_normalize_market_data():
    """Test normalization of raw market data."""
    raw_data = {
        "symbol": "AAPL",
        "timestamp": "2024-01-01T12:00:00Z",
        "open": 150.0,
        "high": 152.5,
        "low": 149.5,
        "close": 151.0,
        "volume": 1000000,
        "source": "simulator",
    }

    normalized = normalize_market_data(raw_data)

    assert normalized["symbol"] == "AAPL"
    assert normalized["timestamp"] == "2024-01-01T12:00:00Z"
    assert normalized["open"] == 150.0
    assert normalized["high"] == 152.5
    assert normalized["low"] == 149.5
    assert normalized["close"] == 151.0
    assert normalized["volume"] == 1000000
    assert normalized["source"] == "simulator"


def test_normalize_market_data_missing_source():
    """Test normalization when source is missing."""
    raw_data = {
        "symbol": "TSLA",
        "timestamp": "2024-01-01T12:00:00Z",
        "open": 200.0,
        "high": 205.0,
        "low": 198.0,
        "close": 203.0,
        "volume": 500000,
    }

    normalized = normalize_market_data(raw_data)

    assert normalized["source"] == "unknown"


def test_validate_schema_valid():
    """Test schema validation with valid data."""
    valid_data = {
        "symbol": "AAPL",
        "timestamp": "2024-01-01T12:00:00Z",
        "open": 150.0,
        "high": 152.5,
        "low": 149.5,
        "close": 151.0,
        "volume": 1000000,
        "source": "simulator",
    }

    assert validate_schema(valid_data, "market_normalized") is True


def test_validate_schema_invalid():
    """Test schema validation with invalid data."""
    invalid_data = {
        "symbol": "AAPL",
        # missing required fields
    }

    assert validate_schema(invalid_data, "market_normalized") is False

