"""
Monitoring Agent Service
Tracks positions, P&L, and provides metrics endpoint.
"""
import asyncio
import json
import logging
import os
from collections import deque

from fastapi import FastAPI
from pydantic import BaseModel

from kafka_handler import KafkaHandler
from logic import PositionTracker

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "service": "monitoring_agent", "message": "%(message)s"}',
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(title="Monitoring Agent", version="1.0.0")

# In-memory buffer for debug endpoint
last_messages = deque(maxlen=50)

# Position tracker
tracker = PositionTracker(
    max_daily_loss=float(os.getenv("MAX_DAILY_LOSS", "5000"))
)


class HealthResponse(BaseModel):
    status: str
    service: str


@app.on_event("startup")
async def startup_event():
    """Start Kafka consumers in background."""
    logger.info("Starting Monitoring Agent service")

    # Consumer for fills
    fills_handler = KafkaHandler(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
        topics=["fills", "orders"],
        group_id=f"{os.getenv('KAFKA_GROUP_ID_PREFIX', 'trading-agent')}-monitoring",
    )

    async def process_message(topic: str, data: dict):
        """Process incoming fills and orders."""
        try:
            if topic == "fills":
                # Update position tracker with fill
                tracker.process_fill(data)

                logger.info(
                    f"Processed fill: {data['symbol']} {data['side']} "
                    f"{data['filled_size']} @ {data['filled_price']}"
                )

                # Check for daily loss alert
                pnl = tracker.get_pnl()
                if pnl["realized_pnl"] < -tracker.max_daily_loss:
                    logger.warning(
                        f"ALERT: Daily loss limit exceeded! "
                        f"Realized P&L: ${pnl['realized_pnl']:.2f}"
                    )

            elif topic == "orders":
                # Track open orders
                tracker.track_order(data)

                logger.debug(f"Tracked order: {data['order_id']}")

            # Store for debug endpoint
            last_messages.append({"topic": topic, "data": data})

        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)

    # Start background task
    asyncio.create_task(fills_handler.run(process_message))


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "monitoring_agent"}


@app.get("/metrics")
async def metrics():
    """
    Return current metrics including positions, P&L, and open orders.
    """
    positions = tracker.get_positions()
    pnl = tracker.get_pnl()
    orders = tracker.get_open_orders()

    return {
        "positions": positions,
        "unrealized_pnl": pnl["unrealized_pnl"],
        "realized_pnl": pnl["realized_pnl"],
        "total_pnl": pnl["total_pnl"],
        "open_orders": orders,
        "trade_count": pnl["trade_count"],
    }


@app.get("/debug/last_messages")
async def debug_last_messages():
    """Return last N processed messages for debugging."""
    return {"count": len(last_messages), "messages": list(last_messages)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8007)

