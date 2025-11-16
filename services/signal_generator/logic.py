"""
Business logic for signal generation using momentum strategy.
"""
import uuid
from datetime import datetime
from typing import Optional


class SignalStrategy:
    """
    Momentum-based signal generation strategy.

    Rules:
    - BUY: ma_20 > ma_50 AND rsi < 70 AND volume_spike > 1.5
    - SELL: ma_20 < ma_50 AND rsi > 30 AND volume_spike > 1.5
    """

    def __init__(self, max_size_hint: float = 1000.0):
        """
        Initialize strategy.

        Args:
            max_size_hint: Maximum size hint to cap signals
        """
        self.max_size_hint = max_size_hint

    def generate_signal(self, indicators: dict) -> Optional[dict]:
        """
        Generate a trading signal based on momentum indicators.

        Args:
            indicators: Dictionary containing technical indicators

        Returns:
            Signal dictionary or None if no signal
        """
        symbol = indicators["symbol"]
        ma_20 = indicators.get("ma_20")
        ma_50 = indicators.get("ma_50")
        rsi = indicators.get("rsi")
        volume_spike = indicators.get("volume_spike")

        # Check if we have all required indicators
        if None in [ma_20, ma_50, rsi, volume_spike]:
            return None

        side = None
        confidence = 0.0
        features = {
            "ma_20": ma_20,
            "ma_50": ma_50,
            "rsi": rsi,
            "volume_spike": volume_spike,
        }

        # BUY signal logic
        if ma_20 > ma_50 and rsi < 70 and volume_spike > 1.5:
            side = "BUY"

            # Calculate confidence based on strength of indicators
            ma_spread = (ma_20 - ma_50) / ma_50 * 100  # Percentage spread
            rsi_strength = (70 - rsi) / 70  # How far below overbought
            volume_strength = min(volume_spike / 3.0, 1.0)  # Normalize to 0-1

            confidence = (ma_spread * 0.3 + rsi_strength * 0.3 + volume_strength * 0.4)
            confidence = min(max(confidence, 0.0), 1.0)  # Clamp to 0-1

        # SELL signal logic
        elif ma_20 < ma_50 and rsi > 30 and volume_spike > 1.5:
            side = "SELL"

            # Calculate confidence based on strength of indicators
            ma_spread = (ma_50 - ma_20) / ma_50 * 100  # Percentage spread
            rsi_strength = (rsi - 30) / 70  # How far above oversold
            volume_strength = min(volume_spike / 3.0, 1.0)  # Normalize to 0-1

            confidence = (ma_spread * 0.3 + rsi_strength * 0.3 + volume_strength * 0.4)
            confidence = min(max(confidence, 0.0), 1.0)  # Clamp to 0-1

        # No signal if conditions not met
        if side is None:
            return None

        # Calculate size hint based on volume spike and confidence
        # Higher volume spike and confidence = larger position
        base_size = 100.0
        size_multiplier = min(volume_spike, 3.0) * confidence
        size_hint = min(base_size * size_multiplier, self.max_size_hint)

        # Generate signal
        signal = {
            "signal_id": str(uuid.uuid4()),
            "symbol": symbol,
            "side": side,
            "size_hint": round(size_hint, 2),
            "price_hint": None,  # Could add last price if available
            "confidence": round(confidence, 2),
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "features": features,
        }

        return signal

