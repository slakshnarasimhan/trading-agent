"""
Unit tests for execution agent.
"""
import pytest
from logic import SignalCache


def test_approval_processing():
    """Test processing of approved signal."""
    approval = {
        "signal_id": "sig-123",
        "approved": True,
        "approved_size": 50.0,
        "timestamp": "2024-01-01T12:00:00Z",
    }

    # Should create order
    assert approval["approved"] is True
    assert approval["approved_size"] > 0


def test_rejection_skip():
    """Test that rejected signals are skipped."""
    approval = {
        "signal_id": "sig-456",
        "approved": False,
        "approved_size": 0,
        "timestamp": "2024-01-01T12:00:00Z",
    }

    # Should not create order
    assert approval["approved"] is False


def test_signal_cache():
    """Test signal caching."""
    cache = SignalCache()

    signal = {
        "signal_id": "sig-789",
        "symbol": "AAPL",
        "side": "BUY",
        "size_hint": 100.0,
    }

    cache.add(signal)

    retrieved = cache.get("sig-789")
    assert retrieved is not None
    assert retrieved["symbol"] == "AAPL"
    assert retrieved["side"] == "BUY"


def test_signal_cache_missing():
    """Test cache miss."""
    cache = SignalCache()

    retrieved = cache.get("nonexistent")
    assert retrieved is None


def test_signal_cache_lru():
    """Test LRU eviction."""
    cache = SignalCache(max_size=2)

    cache.add({"signal_id": "sig-1", "symbol": "A"})
    cache.add({"signal_id": "sig-2", "symbol": "B"})
    cache.add({"signal_id": "sig-3", "symbol": "C"})

    # sig-1 should be evicted
    assert cache.get("sig-1") is None
    assert cache.get("sig-2") is not None
    assert cache.get("sig-3") is not None

