"""
Unit tests for position tracking and P&L calculation.
"""
import pytest
from logic import PositionTracker


def test_buy_position():
    """Test opening a BUY position."""
    tracker = PositionTracker()

    fill = {
        "fill_id": "fill-1",
        "order_id": "order-1",
        "symbol": "AAPL",
        "side": "BUY",
        "filled_size": 100.0,
        "filled_price": 150.0,
    }

    tracker.process_fill(fill)

    positions = tracker.get_positions()
    assert "AAPL" in positions
    assert positions["AAPL"]["quantity"] == 100.0
    assert positions["AAPL"]["avg_cost"] == 150.0


def test_sell_position():
    """Test opening a SELL position."""
    tracker = PositionTracker()

    fill = {
        "fill_id": "fill-1",
        "order_id": "order-1",
        "symbol": "TSLA",
        "side": "SELL",
        "filled_size": 50.0,
        "filled_price": 200.0,
    }

    tracker.process_fill(fill)

    positions = tracker.get_positions()
    assert "TSLA" in positions
    assert positions["TSLA"]["quantity"] == -50.0


def test_close_position_profit():
    """Test closing a position with profit."""
    tracker = PositionTracker()

    # Open position
    buy_fill = {
        "fill_id": "fill-1",
        "order_id": "order-1",
        "symbol": "AAPL",
        "side": "BUY",
        "filled_size": 100.0,
        "filled_price": 150.0,
    }
    tracker.process_fill(buy_fill)

    # Close position at higher price
    sell_fill = {
        "fill_id": "fill-2",
        "order_id": "order-2",
        "symbol": "AAPL",
        "side": "SELL",
        "filled_size": 100.0,
        "filled_price": 160.0,
    }
    tracker.process_fill(sell_fill)

    pnl = tracker.get_pnl()
    assert pnl["realized_pnl"] == 1000.0  # (160 - 150) * 100
    assert pnl["trade_count"] == 1

    positions = tracker.get_positions()
    assert "AAPL" not in positions  # Position closed


def test_close_position_loss():
    """Test closing a position with loss."""
    tracker = PositionTracker()

    # Open position
    buy_fill = {
        "fill_id": "fill-1",
        "order_id": "order-1",
        "symbol": "AAPL",
        "side": "BUY",
        "filled_size": 100.0,
        "filled_price": 150.0,
    }
    tracker.process_fill(buy_fill)

    # Close position at lower price
    sell_fill = {
        "fill_id": "fill-2",
        "order_id": "order-2",
        "symbol": "AAPL",
        "side": "SELL",
        "filled_size": 100.0,
        "filled_price": 140.0,
    }
    tracker.process_fill(sell_fill)

    pnl = tracker.get_pnl()
    assert pnl["realized_pnl"] == -1000.0  # (140 - 150) * 100


def test_unrealized_pnl():
    """Test unrealized P&L calculation."""
    tracker = PositionTracker()

    # Open position
    buy_fill = {
        "fill_id": "fill-1",
        "order_id": "order-1",
        "symbol": "AAPL",
        "side": "BUY",
        "filled_size": 100.0,
        "filled_price": 150.0,
    }
    tracker.process_fill(buy_fill)

    # Update price (via another fill)
    another_fill = {
        "fill_id": "fill-2",
        "order_id": "order-2",
        "symbol": "AAPL",
        "side": "BUY",
        "filled_size": 10.0,
        "filled_price": 155.0,
    }
    tracker.process_fill(another_fill)

    pnl = tracker.get_pnl()
    # Position is now 110 shares with weighted avg cost
    # Unrealized should be positive
    assert pnl["unrealized_pnl"] > 0


def test_average_cost():
    """Test average cost calculation when adding to position."""
    tracker = PositionTracker()

    # First buy
    fill1 = {
        "fill_id": "fill-1",
        "order_id": "order-1",
        "symbol": "AAPL",
        "side": "BUY",
        "filled_size": 100.0,
        "filled_price": 150.0,
    }
    tracker.process_fill(fill1)

    # Second buy at different price
    fill2 = {
        "fill_id": "fill-2",
        "order_id": "order-2",
        "symbol": "AAPL",
        "side": "BUY",
        "filled_size": 100.0,
        "filled_price": 160.0,
    }
    tracker.process_fill(fill2)

    positions = tracker.get_positions()
    assert positions["AAPL"]["quantity"] == 200.0
    assert positions["AAPL"]["avg_cost"] == 155.0  # (150 + 160) / 2

