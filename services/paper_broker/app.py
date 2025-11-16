"""
Paper Broker Service
Simulates order fills with slippage and publishes fill events.
"""
import asyncio
import json
import logging
import os
import random
import uuid
from collections import deque
from datetime import datetime

from confluent_kafka import Producer
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "service": "paper_broker", "message": "%(message)s"}',
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(title="Paper Broker", version="1.0.0")

# In-memory buffer for debug endpoint and idempotency
last_messages = deque(maxlen=50)
processed_orders = {}  # For idempotency: order_id -> fill

# Kafka producer
producer = None

# Configuration
SLIPPAGE_PCT = float(os.getenv("SLIPPAGE_PCT", "0.002"))


class Order(BaseModel):
    order_id: str
    signal_id: str
    symbol: str
    side: str
    size: float
    type: str
    timestamp: str


class OrderResponse(BaseModel):
    status: str
    order_id: str
    message: str


class HealthResponse(BaseModel):
    status: str
    service: str


@app.on_event("startup")
async def startup_event():
    """Initialize Kafka producer."""
    global producer
    logger.info("Starting Paper Broker service")

    bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
    producer = Producer({"bootstrap.servers": bootstrap_servers})


def get_market_price(symbol: str) -> float:
    """
    Get current market price for symbol.
    In a real broker, this would query market data.
    """
    # Simplified price database
    prices = {
        "AAPL": 150.0,
        "TSLA": 200.0,
        "RELI": 100.0,
        "UNKNOWN": 100.0,
    }
    base_price = prices.get(symbol, 100.0)

    # Add some random variation
    return base_price * (1 + random.uniform(-0.01, 0.01))


def calculate_fill_price(symbol: str, side: str, slippage_pct: float) -> float:
    """
    Calculate fill price with slippage.

    Args:
        symbol: Symbol ticker
        side: BUY or SELL
        slippage_pct: Slippage percentage

    Returns:
        Fill price
    """
    market_price = get_market_price(symbol)

    # Apply slippage (worse price for trader)
    if side == "BUY":
        fill_price = market_price * (1 + slippage_pct)
    else:  # SELL
        fill_price = market_price * (1 - slippage_pct)

    return fill_price


async def simulate_fill(order: Order):
    """
    Simulate order fill asynchronously.

    Args:
        order: Order to fill
    """
    # Check idempotency
    if order.order_id in processed_orders:
        logger.info(f"Order {order.order_id} already processed (idempotent)")
        return

    # Simulate processing delay
    await asyncio.sleep(random.uniform(0.1, 0.5))

    # Calculate fill price with slippage
    fill_price = calculate_fill_price(order.symbol, order.side, SLIPPAGE_PCT)

    # Create fill event
    fill = {
        "fill_id": str(uuid.uuid4()),
        "order_id": order.order_id,
        "symbol": order.symbol,
        "side": order.side,
        "filled_size": order.size,
        "filled_price": round(fill_price, 2),
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }

    # Store for idempotency
    processed_orders[order.order_id] = fill

    # Store for debug endpoint
    last_messages.append({"order": order.dict(), "fill": fill})

    # Publish fill to Kafka
    try:
        producer.produce(
            "fills",
            key=order.order_id.encode("utf-8"),
            value=json.dumps(fill).encode("utf-8"),
        )
        producer.flush()

        logger.info(
            f"Filled order {order.order_id}: {order.symbol} {order.side} "
            f"{order.size} @ {fill_price:.2f}"
        )

    except Exception as e:
        logger.error(f"Failed to publish fill: {e}", exc_info=True)


@app.post("/orders", response_model=OrderResponse)
async def create_order(order: Order):
    """
    Accept an order and simulate fill.

    Args:
        order: Order details

    Returns:
        Order acceptance response
    """
    logger.info(f"Received order: {order.order_id} - {order.symbol} {order.side} {order.size}")

    # Validate order
    if order.size <= 0:
        raise HTTPException(status_code=400, detail="Invalid order size")

    # Start async fill simulation in background
    asyncio.create_task(simulate_fill(order))

    return {
        "status": "accepted",
        "order_id": order.order_id,
        "message": "Order accepted and will be filled shortly",
    }


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "paper_broker"}


@app.get("/debug/last_messages")
async def debug_last_messages():
    """Return last N processed messages for debugging."""
    return {"count": len(last_messages), "messages": list(last_messages)}


@app.get("/orders/{order_id}")
async def get_order_status(order_id: str):
    """Get the status of an order."""
    if order_id in processed_orders:
        return {"status": "filled", "fill": processed_orders[order_id]}
    else:
        return {"status": "pending"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8006)

