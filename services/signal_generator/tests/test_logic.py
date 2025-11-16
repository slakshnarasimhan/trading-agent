"""
Unit tests for signal generation logic.
"""
import pytest
from logic import SignalStrategy


def test_buy_signal_generation():
    """Test BUY signal generation."""
    strategy = SignalStrategy()

    indicators = {
        "symbol": "AAPL",
        "ma_20": 155.0,
        "ma_50": 150.0,  # ma_20 > ma_50 (bullish)
        "rsi": 60.0,  # < 70 (not overbought)
        "volume_spike": 2.0,  # > 1.5 (high volume)
    }

    signal = strategy.generate_signal(indicators)

    assert signal is not None
    assert signal["symbol"] == "AAPL"
    assert signal["side"] == "BUY"
    assert signal["confidence"] > 0
    assert signal["size_hint"] > 0
    assert "signal_id" in signal
    assert "features" in signal


def test_sell_signal_generation():
    """Test SELL signal generation."""
    strategy = SignalStrategy()

    indicators = {
        "symbol": "TSLA",
        "ma_20": 145.0,
        "ma_50": 150.0,  # ma_20 < ma_50 (bearish)
        "rsi": 40.0,  # > 30 (not oversold)
        "volume_spike": 2.5,  # > 1.5 (high volume)
    }

    signal = strategy.generate_signal(indicators)

    assert signal is not None
    assert signal["symbol"] == "TSLA"
    assert signal["side"] == "SELL"
    assert signal["confidence"] > 0
    assert signal["size_hint"] > 0


def test_no_signal_volume_too_low():
    """Test no signal when volume spike is too low."""
    strategy = SignalStrategy()

    indicators = {
        "symbol": "AAPL",
        "ma_20": 155.0,
        "ma_50": 150.0,
        "rsi": 60.0,
        "volume_spike": 1.0,  # Too low
    }

    signal = strategy.generate_signal(indicators)
    assert signal is None


def test_no_signal_rsi_overbought():
    """Test no signal when RSI is overbought."""
    strategy = SignalStrategy()

    indicators = {
        "symbol": "AAPL",
        "ma_20": 155.0,
        "ma_50": 150.0,
        "rsi": 75.0,  # Overbought
        "volume_spike": 2.0,
    }

    signal = strategy.generate_signal(indicators)
    assert signal is None


def test_size_hint_capped():
    """Test that size hint is capped at max."""
    strategy = SignalStrategy(max_size_hint=500.0)

    indicators = {
        "symbol": "AAPL",
        "ma_20": 165.0,
        "ma_50": 150.0,
        "rsi": 50.0,
        "volume_spike": 5.0,  # Very high
    }

    signal = strategy.generate_signal(indicators)

    assert signal is not None
    assert signal["size_hint"] <= 500.0


def test_missing_indicators():
    """Test handling of missing indicators."""
    strategy = SignalStrategy()

    indicators = {
        "symbol": "AAPL",
        "ma_20": 155.0,
        # Missing other indicators
    }

    signal = strategy.generate_signal(indicators)
    assert signal is None

