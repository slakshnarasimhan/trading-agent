"""
Business logic for execution agent (signal caching).
"""
from typing import Dict, Optional


class SignalCache:
    """
    Cache for storing signals by signal_id for later retrieval.
    Needed because approvals only contain signal_id, not full signal details.
    """

    def __init__(self, max_size: int = 1000):
        """
        Initialize signal cache.

        Args:
            max_size: Maximum number of signals to cache
        """
        self.max_size = max_size
        self.cache: Dict[str, dict] = {}

    def add(self, signal: dict):
        """
        Add a signal to the cache.

        Args:
            signal: Signal dictionary with signal_id
        """
        signal_id = signal.get("signal_id")
        if not signal_id:
            return

        self.cache[signal_id] = signal

        # Simple LRU: remove oldest if cache is too large
        if len(self.cache) > self.max_size:
            # Remove first (oldest) item
            first_key = next(iter(self.cache))
            del self.cache[first_key]

    def get(self, signal_id: str) -> Optional[dict]:
        """
        Get a signal from the cache.

        Args:
            signal_id: Signal ID to retrieve

        Returns:
            Signal dictionary or None if not found
        """
        return self.cache.get(signal_id)

