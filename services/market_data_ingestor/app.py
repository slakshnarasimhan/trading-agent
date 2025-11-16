"""
Market Data Ingestor Service
Normalizes raw market data from simulator and publishes to market.normalized topic.
"""
import asyncio
import json
import logging
import os
from collections import deque
from typing import List

from fastapi import FastAPI
from pydantic import BaseModel

from kafka_handler import KafkaHandler
from logic import normalize_market_data, validate_schema

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "service": "market_data_ingestor", "message": "%(message)s"}',
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(title="Market Data Ingestor", version="1.0.0")

# In-memory buffer for debug endpoint
last_messages = deque(maxlen=50)


class HealthResponse(BaseModel):
    status: str
    service: str


class DebugMessage(BaseModel):
    raw: dict
    normalized: dict


@app.on_event("startup")
async def startup_event():
    """Start Kafka consumer in background."""
    logger.info("Starting Market Data Ingestor service")

    kafka_handler = KafkaHandler(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
        input_topic="market.raw",
        output_topic="market.normalized",
        group_id=f"{os.getenv('KAFKA_GROUP_ID_PREFIX', 'trading-agent')}-ingestor",
    )

    async def process_message(raw_data: dict):
        """Process incoming raw market data."""
        try:
            # Normalize the data
            normalized = normalize_market_data(raw_data)

            # Validate schema
            if not validate_schema(normalized, "market_normalized"):
                logger.error(f"Schema validation failed for {raw_data.get('symbol')}")
                return None

            # Store for debug endpoint
            last_messages.append({"raw": raw_data, "normalized": normalized})

            logger.debug(f"Normalized data for {normalized['symbol']}")
            return normalized

        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            return None

    # Start background task
    asyncio.create_task(kafka_handler.run(process_message))


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "market_data_ingestor"}


@app.get("/debug/last_messages")
async def debug_last_messages():
    """Return last N processed messages for debugging."""
    return {"count": len(last_messages), "messages": list(last_messages)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)

