"""
Execution Agent Service
Converts approved signals into orders and sends to paper broker.
"""
import asyncio
import json
import logging
import os
import uuid
from collections import deque
from datetime import datetime

import httpx
from fastapi import FastAPI
from pydantic import BaseModel

from kafka_handler import KafkaHandler
from logic import SignalCache

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "service": "execution_agent", "message": "%(message)s"}',
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(title="Execution Agent", version="1.0.0")

# In-memory buffer for debug endpoint
last_messages = deque(maxlen=50)

# Paper broker URL
PAPER_BROKER_URL = os.getenv("PAPER_BROKER_URL", "http://paper_broker:8006")

# Signal cache to map signal_id to signal details
signal_cache = SignalCache()


class HealthResponse(BaseModel):
    status: str
    service: str


@app.on_event("startup")
async def startup_event():
    """Start Kafka consumers in background."""
    logger.info("Starting Execution Agent service")

    # Consumer for signals (to cache them)
    signal_handler = KafkaHandler(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
        input_topic="signals",
        output_topics={},
        group_id=f"{os.getenv('KAFKA_GROUP_ID_PREFIX', 'trading-agent')}-exec-signals",
    )

    async def cache_signal(signal: dict):
        """Cache signal for later use."""
        signal_cache.add(signal)
        logger.debug(f"Cached signal {signal['signal_id']}")
        return None

    # Consumer for approvals
    approval_handler = KafkaHandler(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
        input_topic="pretrade.approvals",
        output_topics={
            "orders": "orders",
            "audit": "audit.events",
        },
        group_id=f"{os.getenv('KAFKA_GROUP_ID_PREFIX', 'trading-agent')}-execution",
    )

    async def process_message(approval: dict):
        """Process approved signals and create orders."""
        try:
            # Only process approved signals
            if not approval.get("approved"):
                logger.info(f"Skipping rejected signal {approval['signal_id']}")
                return None

            signal_id = approval["signal_id"]
            approved_size = approval["approved_size"]

            if approved_size <= 0:
                logger.warning(f"Approved size is 0 for signal {signal_id}")
                return None

            # Get original signal from cache
            signal = signal_cache.get(signal_id)
            if not signal:
                logger.error(f"Signal {signal_id} not found in cache")
                return None

            # Create order
            order_id = str(uuid.uuid4())
            order = {
                "order_id": order_id,
                "signal_id": signal_id,
                "symbol": signal["symbol"],
                "side": signal["side"],
                "size": approved_size,
                "type": "MARKET",
                "timestamp": datetime.utcnow().isoformat() + "Z",
            }

            # Send to paper broker
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{PAPER_BROKER_URL}/orders",
                        json=order,
                        timeout=5.0,
                    )
                    response.raise_for_status()
                    broker_response = response.json()

                logger.info(
                    f"Order {order_id} sent to paper broker: {signal['symbol']} "
                    f"{signal['side']} {approved_size}"
                )

            except Exception as e:
                logger.error(f"Failed to send order to broker: {e}")
                return None

            # Store for debug endpoint
            last_messages.append({"approval": approval, "order": order})

            # Create audit event
            audit_event = {
                "event_type": "order_created",
                "timestamp": order["timestamp"],
                "order_id": order_id,
                "signal_id": signal_id,
                "symbol": signal["symbol"],
                "side": signal["side"],
                "size": approved_size,
            }

            return {"orders": order, "audit": audit_event}

        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            return None

    # Start background tasks
    asyncio.create_task(signal_handler.run(cache_signal))
    asyncio.create_task(approval_handler.run(process_message))


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "execution_agent"}


@app.get("/debug/last_messages")
async def debug_last_messages():
    """Return last N processed messages for debugging."""
    return {"count": len(last_messages), "messages": list(last_messages)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8005)

