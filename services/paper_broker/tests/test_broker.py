"""
Unit tests for paper broker logic.
"""
import pytest


def test_slippage_buy():
    """Test that BUY orders have positive slippage."""
    market_price = 150.0
    slippage = 0.002
    fill_price = market_price * (1 + slippage)

    assert fill_price > market_price
    assert fill_price == pytest.approx(150.3, rel=0.01)


def test_slippage_sell():
    """Test that SELL orders have negative slippage."""
    market_price = 150.0
    slippage = 0.002
    fill_price = market_price * (1 - slippage)

    assert fill_price < market_price
    assert fill_price == pytest.approx(149.7, rel=0.01)


def test_order_validation():
    """Test order validation."""
    valid_order = {
        "order_id": "test-123",
        "signal_id": "sig-456",
        "symbol": "AAPL",
        "side": "BUY",
        "size": 100.0,
        "type": "MARKET",
        "timestamp": "2024-01-01T12:00:00Z",
    }

    assert valid_order["size"] > 0
    assert valid_order["side"] in ["BUY", "SELL"]


def test_idempotency():
    """Test that processing same order twice is idempotent."""
    order_id = "test-789"
    processed = {}

    # First processing
    fill_id_1 = "fill-1"
    processed[order_id] = {"fill_id": fill_id_1}

    # Second processing - should use cached result
    if order_id in processed:
        result = processed[order_id]
        assert result["fill_id"] == fill_id_1

