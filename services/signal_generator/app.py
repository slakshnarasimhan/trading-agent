"""
Signal Generator Service
Generates BUY/SELL signals based on momentum strategy.
"""
import asyncio
import json
import logging
import os
from collections import deque

from fastapi import FastAPI
from pydantic import BaseModel

from kafka_handler import KafkaHandler
from logic import SignalStrategy

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "service": "signal_generator", "message": "%(message)s"}',
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(title="Signal Generator", version="1.0.0")

# In-memory buffer for debug endpoint
last_messages = deque(maxlen=50)

# Signal strategy
strategy = SignalStrategy()


class HealthResponse(BaseModel):
    status: str
    service: str


@app.on_event("startup")
async def startup_event():
    """Start Kafka consumer in background."""
    logger.info("Starting Signal Generator service")

    kafka_handler = KafkaHandler(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
        input_topic="indicators",
        output_topics={
            "signals": "signals",
            "audit": "audit.events",
        },
        group_id=f"{os.getenv('KAFKA_GROUP_ID_PREFIX', 'trading-agent')}-signalgen",
    )

    async def process_message(indicators: dict):
        """Process incoming indicators and generate signals."""
        try:
            # Generate signal based on momentum strategy
            signal = strategy.generate_signal(indicators)

            if signal:
                # Store for debug endpoint
                last_messages.append({"indicators": indicators, "signal": signal})

                logger.info(
                    f"Generated {signal['side']} signal for {signal['symbol']}: "
                    f"confidence={signal['confidence']:.2f}"
                )

                # Also create audit event
                audit_event = {
                    "event_type": "signal_generated",
                    "timestamp": signal["timestamp"],
                    "signal_id": signal["signal_id"],
                    "symbol": signal["symbol"],
                    "side": signal["side"],
                    "confidence": signal["confidence"],
                }

                return {"signals": signal, "audit": audit_event}

            return None

        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            return None

    # Start background task
    asyncio.create_task(kafka_handler.run(process_message))


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "signal_generator"}


@app.get("/debug/last_messages")
async def debug_last_messages():
    """Return last N processed messages for debugging."""
    return {"count": len(last_messages), "messages": list(last_messages)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8003)

