"""
Unit tests for risk management logic.
"""
import pytest
from logic import RiskManager


def test_approve_within_limits():
    """Test approval when signal is within all limits."""
    risk_mgr = RiskManager(max_notional=50000, max_symbol_exposure=0.3)

    signal = {
        "signal_id": "test-123",
        "symbol": "AAPL",
        "side": "BUY",
        "size_hint": 100.0,
        "price_hint": 150.0,
    }

    approval = risk_mgr.check_signal(signal)

    assert approval["approved"] is True
    assert approval["approved_size"] == 100.0
    assert approval["signal_id"] == "test-123"


def test_reject_notional_limit():
    """Test size adjustment when notional limit is exceeded."""
    risk_mgr = RiskManager(max_notional=10000, max_symbol_exposure=0.5)

    signal = {
        "signal_id": "test-456",
        "symbol": "AAPL",
        "side": "BUY",
        "size_hint": 1000.0,  # 1000 * 150 = 150,000 > 10,000
        "price_hint": 150.0,
    }

    approval = risk_mgr.check_signal(signal)

    assert approval["approved"] is True
    assert approval["approved_size"] < 1000.0
    assert approval["approved_size"] == pytest.approx(10000 / 150, rel=0.01)
    assert "notional limit" in " ".join(approval["reasons"]).lower()


def test_reject_symbol_exposure():
    """Test rejection when symbol exposure limit is exceeded."""
    risk_mgr = RiskManager(
        max_notional=100000,
        max_symbol_exposure=0.1,
        initial_capital=100000,
    )

    # First signal - should be approved
    signal1 = {
        "signal_id": "test-1",
        "symbol": "AAPL",
        "side": "BUY",
        "size_hint": 60.0,  # 60 * 150 = 9,000 (9% of capital)
        "price_hint": 150.0,
    }

    approval1 = risk_mgr.check_signal(signal1)
    assert approval1["approved"] is True

    # Second signal - should be rejected (would exceed 10% limit)
    signal2 = {
        "signal_id": "test-2",
        "symbol": "AAPL",
        "side": "BUY",
        "size_hint": 50.0,  # Would bring total to 16.5k (16.5%)
        "price_hint": 150.0,
    }

    approval2 = risk_mgr.check_signal(signal2)
    # Should either be rejected or heavily adjusted
    if approval2["approved"]:
        assert approval2["approved_size"] < signal2["size_hint"]
    else:
        assert "exposure" in " ".join(approval2["reasons"]).lower()


def test_position_tracking():
    """Test that positions are tracked correctly."""
    risk_mgr = RiskManager()

    signal = {
        "signal_id": "test-789",
        "symbol": "TSLA",
        "side": "BUY",
        "size_hint": 50.0,
        "price_hint": 200.0,
    }

    risk_mgr.check_signal(signal)

    positions = risk_mgr.get_positions()
    assert "TSLA" in positions["positions"]
    assert positions["positions"]["TSLA"] == 50.0


def test_sell_reduces_position():
    """Test that SELL signals reduce position."""
    risk_mgr = RiskManager()

    # BUY signal
    buy_signal = {
        "signal_id": "buy-1",
        "symbol": "AAPL",
        "side": "BUY",
        "size_hint": 100.0,
        "price_hint": 150.0,
    }
    risk_mgr.check_signal(buy_signal)

    # SELL signal
    sell_signal = {
        "signal_id": "sell-1",
        "symbol": "AAPL",
        "side": "SELL",
        "size_hint": 30.0,
        "price_hint": 150.0,
    }
    risk_mgr.check_signal(sell_signal)

    positions = risk_mgr.get_positions()
    assert positions["positions"]["AAPL"] == 70.0  # 100 - 30

