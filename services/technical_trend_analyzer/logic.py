"""
Business logic for technical indicator calculations.
"""
from collections import defaultdict, deque
from typing import Dict, Optional

import numpy as np


class IndicatorCalculator:
    """
    Calculates technical indicators for multiple symbols.
    Maintains rolling windows of price/volume data.
    """

    def __init__(self, window_size: int = 50):
        """
        Initialize calculator.

        Args:
            window_size: Maximum number of periods to keep in memory
        """
        self.window_size = window_size
        # Store data per symbol: {symbol: {"close": deque, "volume": deque, "timestamps": deque}}
        self.data: Dict[str, Dict] = defaultdict(lambda: {
            "close": deque(maxlen=window_size),
            "volume": deque(maxlen=window_size),
            "timestamps": deque(maxlen=window_size),
        })

    def add_data_point(self, symbol: str, timestamp: str, close: float, volume: float):
        """
        Add a new data point for a symbol.

        Args:
            symbol: Symbol ticker
            timestamp: ISO timestamp
            close: Close price
            volume: Volume
        """
        self.data[symbol]["close"].append(close)
        self.data[symbol]["volume"].append(volume)
        self.data[symbol]["timestamps"].append(timestamp)

    def calculate_ma(self, prices: deque, period: int) -> Optional[float]:
        """
        Calculate moving average.

        Args:
            prices: Price data
            period: MA period

        Returns:
            MA value or None if insufficient data
        """
        if len(prices) < period:
            return None

        recent = list(prices)[-period:]
        return float(np.mean(recent))

    def calculate_rsi(self, prices: deque, period: int = 14) -> Optional[float]:
        """
        Calculate RSI (Relative Strength Index).

        Args:
            prices: Price data
            period: RSI period

        Returns:
            RSI value (0-100) or None if insufficient data
        """
        if len(prices) < period + 1:
            return None

        # Get recent prices
        recent = list(prices)[-(period + 1):]

        # Calculate price changes
        deltas = np.diff(recent)

        # Separate gains and losses
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)

        # Calculate average gain and loss
        avg_gain = np.mean(gains)
        avg_loss = np.mean(losses)

        if avg_loss == 0:
            return 100.0

        # Calculate RS and RSI
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return float(rsi)

    def calculate_volume_spike(self, volumes: deque, period: int = 20) -> Optional[float]:
        """
        Calculate volume spike ratio.

        Args:
            volumes: Volume data
            period: Averaging period

        Returns:
            Volume spike ratio or None if insufficient data
        """
        if len(volumes) < period:
            return None

        recent = list(volumes)
        current_volume = recent[-1]
        avg_volume = np.mean(recent[-period:])

        if avg_volume == 0:
            return 1.0

        return float(current_volume / avg_volume)

    def calculate_indicators(self, symbol: str, timestamp: str) -> Optional[dict]:
        """
        Calculate all indicators for a symbol.

        Args:
            symbol: Symbol ticker
            timestamp: Current timestamp

        Returns:
            Dictionary of indicators or None if insufficient data
        """
        if symbol not in self.data:
            return None

        close_prices = self.data[symbol]["close"]
        volumes = self.data[symbol]["volume"]

        # Need at least 50 data points for all indicators
        if len(close_prices) < 50:
            return None

        # Calculate indicators
        ma_20 = self.calculate_ma(close_prices, 20)
        ma_50 = self.calculate_ma(close_prices, 50)
        rsi = self.calculate_rsi(close_prices, 14)
        volume_spike = self.calculate_volume_spike(volumes, 20)

        # Check if we have all values
        if None in [ma_20, ma_50, rsi, volume_spike]:
            return None

        return {
            "symbol": symbol,
            "timeframe": "1m",
            "timestamp": timestamp,
            "ma_20": round(ma_20, 2),
            "ma_50": round(ma_50, 2),
            "rsi": round(rsi, 2),
            "volume_spike": round(volume_spike, 2),
        }

