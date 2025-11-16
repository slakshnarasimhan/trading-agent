"""
Business logic for risk management and pre-trade checks.
"""
from collections import defaultdict
from datetime import datetime
from typing import Dict, List


class RiskManager:
    """
    Performs pre-trade risk checks on trading signals.

    Rules:
    1. Reject if size_hint * estimated_price > MAX_NOTIONAL
    2. Reject if symbol concentration would exceed MAX_SYMBOL_EXPOSURE
    3. Approve otherwise, possibly adjusting approved_size
    """

    def __init__(
        self,
        max_notional: float = 100000.0,
        max_symbol_exposure: float = 0.3,
        initial_capital: float = 1000000.0,
    ):
        """
        Initialize risk manager.

        Args:
            max_notional: Maximum notional value per trade
            max_symbol_exposure: Maximum exposure to single symbol (as fraction of capital)
            initial_capital: Initial capital for exposure calculations
        """
        self.max_notional = max_notional
        self.max_symbol_exposure = max_symbol_exposure
        self.initial_capital = initial_capital

        # Track positions per symbol: {symbol: net_position}
        self.positions: Dict[str, float] = defaultdict(float)

        # Estimated prices (simplified - in production would use market data)
        self.estimated_prices: Dict[str, float] = {}

    def estimate_price(self, signal: dict) -> float:
        """
        Estimate price for a signal.

        Args:
            signal: Trading signal

        Returns:
            Estimated price (simplified - uses price hint or default)
        """
        symbol = signal["symbol"]

        # Use price hint if available
        if signal.get("price_hint"):
            return float(signal["price_hint"])

        # Use cached price if available
        if symbol in self.estimated_prices:
            return self.estimated_prices[symbol]

        # Default price based on typical stock prices
        default_prices = {
            "AAPL": 150.0,
            "TSLA": 200.0,
            "RELI": 100.0,
        }
        return default_prices.get(symbol, 100.0)

    def calculate_notional(self, size: float, price: float) -> float:
        """Calculate notional value of position."""
        return size * price

    def calculate_symbol_exposure(self, symbol: str, additional_size: float, price: float) -> float:
        """
        Calculate symbol exposure as fraction of capital.

        Args:
            symbol: Symbol ticker
            additional_size: Additional position size being considered
            price: Estimated price

        Returns:
            Exposure as fraction (0-1)
        """
        current_position = self.positions[symbol]
        new_position = abs(current_position + additional_size)
        new_notional = new_position * price

        return new_notional / self.initial_capital

    def check_signal(self, signal: dict) -> dict:
        """
        Perform risk checks on a signal.

        Args:
            signal: Trading signal to check

        Returns:
            Approval dictionary with decision and reasons
        """
        signal_id = signal["signal_id"]
        symbol = signal["symbol"]
        side = signal["side"]
        size_hint = signal["size_hint"]

        # Estimate price
        price = self.estimate_price(signal)
        self.estimated_prices[symbol] = price

        # Track reasons for rejection/adjustment
        reasons: List[str] = []
        approved = True
        approved_size = size_hint

        # Check 1: Notional limit
        notional = self.calculate_notional(size_hint, price)
        if notional > self.max_notional:
            # Adjust size to max notional
            approved_size = self.max_notional / price
            reasons.append(f"Size adjusted from {size_hint} to {approved_size:.2f} due to notional limit")

        # Determine position direction
        position_delta = approved_size if side == "BUY" else -approved_size

        # Check 2: Symbol concentration
        exposure = self.calculate_symbol_exposure(symbol, position_delta, price)
        if exposure > self.max_symbol_exposure:
            # Calculate max allowed size
            max_notional = self.max_symbol_exposure * self.initial_capital
            current_notional = abs(self.positions[symbol]) * price
            remaining_notional = max(0, max_notional - current_notional)

            if remaining_notional < price:
                # Can't take any more position
                approved = False
                reasons.append(
                    f"Symbol exposure limit exceeded: {exposure:.2%} > {self.max_symbol_exposure:.2%}"
                )
            else:
                # Adjust to remaining exposure
                approved_size = remaining_notional / price
                reasons.append(
                    f"Size adjusted from {size_hint} to {approved_size:.2f} due to exposure limit"
                )

        # If approved, update positions (tracking what we've approved)
        if approved:
            self.positions[symbol] += position_delta

        # Create approval response
        approval = {
            "signal_id": signal_id,
            "approved": approved,
            "approved_size": round(approved_size, 2) if approved else 0,
            "reasons": reasons if reasons else ["Passed all risk checks"],
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }

        return approval

    def get_positions(self) -> dict:
        """Get current position tracking."""
        return {
            "positions": dict(self.positions),
            "estimated_prices": dict(self.estimated_prices),
            "max_notional": self.max_notional,
            "max_symbol_exposure": self.max_symbol_exposure,
        }

