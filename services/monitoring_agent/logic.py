"""
Business logic for position tracking and P&L calculation.
"""
from collections import defaultdict
from typing import Dict, List


class PositionTracker:
    """
    Tracks positions, P&L, and open orders.
    """

    def __init__(self, max_daily_loss: float = 5000.0):
        """
        Initialize position tracker.

        Args:
            max_daily_loss: Maximum daily loss threshold for alerts
        """
        self.max_daily_loss = max_daily_loss

        # Position tracking: {symbol: {"quantity": float, "avg_cost": float}}
        self.positions: Dict[str, Dict] = defaultdict(lambda: {"quantity": 0.0, "avg_cost": 0.0})

        # Order tracking: {order_id: order_data}
        self.open_orders: Dict[str, dict] = {}

        # P&L tracking
        self.realized_pnl = 0.0
        self.trade_count = 0

        # Latest prices for unrealized P&L
        self.latest_prices: Dict[str, float] = {}

    def process_fill(self, fill: dict):
        """
        Process a fill event and update positions/P&L.

        Args:
            fill: Fill event dictionary
        """
        symbol = fill["symbol"]
        side = fill["side"]
        size = fill["filled_size"]
        price = fill["filled_price"]
        order_id = fill["order_id"]

        # Remove from open orders
        if order_id in self.open_orders:
            del self.open_orders[order_id]

        # Update latest price
        self.latest_prices[symbol] = price

        # Get current position
        position = self.positions[symbol]
        current_qty = position["quantity"]
        current_cost = position["avg_cost"]

        # Calculate position change
        qty_change = size if side == "BUY" else -size

        # Calculate P&L for closing trades
        if current_qty != 0:
            # Check if this is a closing trade (opposite direction)
            if (current_qty > 0 and side == "SELL") or (current_qty < 0 and side == "BUY"):
                # Calculate realized P&L
                closing_qty = min(abs(qty_change), abs(current_qty))
                pnl_per_unit = price - current_cost if current_qty > 0 else current_cost - price
                realized = pnl_per_unit * closing_qty

                self.realized_pnl += realized
                self.trade_count += 1

        # Update position
        new_qty = current_qty + qty_change

        if new_qty == 0:
            # Position closed
            position["quantity"] = 0.0
            position["avg_cost"] = 0.0
        elif abs(new_qty) > abs(current_qty):
            # Adding to position - update average cost
            total_cost = (abs(current_qty) * current_cost) + (abs(qty_change) * price)
            position["avg_cost"] = total_cost / abs(new_qty)
            position["quantity"] = new_qty
        else:
            # Reducing position - keep same average cost
            position["quantity"] = new_qty

    def track_order(self, order: dict):
        """
        Track an open order.

        Args:
            order: Order dictionary
        """
        order_id = order["order_id"]
        self.open_orders[order_id] = order

    def get_positions(self) -> Dict[str, Dict]:
        """
        Get current positions.

        Returns:
            Dictionary of positions by symbol
        """
        # Filter out zero positions
        return {
            symbol: pos
            for symbol, pos in self.positions.items()
            if pos["quantity"] != 0
        }

    def get_pnl(self) -> dict:
        """
        Calculate current P&L (realized and unrealized).

        Returns:
            Dictionary with P&L metrics
        """
        # Calculate unrealized P&L
        unrealized_pnl = 0.0

        for symbol, position in self.positions.items():
            if position["quantity"] == 0:
                continue

            # Need current price for unrealized P&L
            if symbol not in self.latest_prices:
                continue

            current_price = self.latest_prices[symbol]
            avg_cost = position["avg_cost"]
            quantity = position["quantity"]

            # Calculate unrealized P&L
            if quantity > 0:
                unrealized_pnl += (current_price - avg_cost) * quantity
            else:
                unrealized_pnl += (avg_cost - current_price) * abs(quantity)

        total_pnl = self.realized_pnl + unrealized_pnl

        return {
            "realized_pnl": round(self.realized_pnl, 2),
            "unrealized_pnl": round(unrealized_pnl, 2),
            "total_pnl": round(total_pnl, 2),
            "trade_count": self.trade_count,
        }

    def get_open_orders(self) -> List[dict]:
        """
        Get list of open orders.

        Returns:
            List of open order dictionaries
        """
        return list(self.open_orders.values())

