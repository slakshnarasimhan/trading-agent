"""
Unit tests for technical indicator calculations.
"""
import pytest
from logic import IndicatorCalculator


def test_calculate_ma():
    """Test moving average calculation."""
    calc = IndicatorCalculator()

    # Add data points
    for i in range(30):
        calc.add_data_point("TEST", f"2024-01-01T{i:02d}:00:00Z", 100 + i, 1000)

    ma_20 = calc.calculate_ma(calc.data["TEST"]["close"], 20)
    assert ma_20 is not None
    assert 100 < ma_20 < 130

    ma_50 = calc.calculate_ma(calc.data["TEST"]["close"], 50)
    assert ma_50 is None  # Not enough data


def test_calculate_rsi():
    """Test RSI calculation."""
    calc = IndicatorCalculator()

    # Add trending up data
    for i in range(20):
        calc.add_data_point("TEST", f"2024-01-01T{i:02d}:00:00Z", 100 + i * 2, 1000)

    rsi = calc.calculate_rsi(calc.data["TEST"]["close"], 14)
    assert rsi is not None
    assert 50 < rsi <= 100  # Uptrend should have high RSI


def test_calculate_volume_spike():
    """Test volume spike calculation."""
    calc = IndicatorCalculator()

    # Add normal volume
    for i in range(25):
        volume = 1000 if i < 24 else 3000  # Spike on last
        calc.add_data_point("TEST", f"2024-01-01T{i:02d}:00:00Z", 100, volume)

    spike = calc.calculate_volume_spike(calc.data["TEST"]["volume"], 20)
    assert spike is not None
    assert spike > 2.5  # Should detect the spike


def test_calculate_indicators():
    """Test full indicator calculation."""
    calc = IndicatorCalculator()

    # Add enough data points
    for i in range(60):
        calc.add_data_point("AAPL", f"2024-01-01T{i:02d}:00:00Z", 150 + i * 0.5, 1000000)

    indicators = calc.calculate_indicators("AAPL", "2024-01-01T59:00:00Z")

    assert indicators is not None
    assert indicators["symbol"] == "AAPL"
    assert "ma_20" in indicators
    assert "ma_50" in indicators
    assert "rsi" in indicators
    assert "volume_spike" in indicators


def test_insufficient_data():
    """Test behavior with insufficient data."""
    calc = IndicatorCalculator()

    # Add only 10 data points
    for i in range(10):
        calc.add_data_point("TSLA", f"2024-01-01T{i:02d}:00:00Z", 200, 500000)

    indicators = calc.calculate_indicators("TSLA", "2024-01-01T09:00:00Z")
    assert indicators is None  # Not enough data

