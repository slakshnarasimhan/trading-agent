"""
Technical Trend Analyzer Service
Computes technical indicators (MA20, MA50, RSI, volume spike) from normalized market data.
"""
import asyncio
import json
import logging
import os
from collections import deque

from fastapi import FastAPI
from pydantic import BaseModel

from kafka_handler import KafkaHandler
from logic import IndicatorCalculator

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "service": "technical_trend_analyzer", "message": "%(message)s"}',
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(title="Technical Trend Analyzer", version="1.0.0")

# In-memory buffer for debug endpoint
last_messages = deque(maxlen=50)

# Indicator calculator (stateful - maintains price history)
calculator = IndicatorCalculator()


class HealthResponse(BaseModel):
    status: str
    service: str


@app.on_event("startup")
async def startup_event():
    """Start Kafka consumer in background."""
    logger.info("Starting Technical Trend Analyzer service")

    kafka_handler = KafkaHandler(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
        input_topic="market.normalized",
        output_topic="indicators",
        group_id=f"{os.getenv('KAFKA_GROUP_ID_PREFIX', 'trading-agent')}-analyzer",
    )

    async def process_message(market_data: dict):
        """Process incoming normalized market data."""
        try:
            symbol = market_data["symbol"]
            timestamp = market_data["timestamp"]

            # Update calculator with new data
            calculator.add_data_point(
                symbol=symbol,
                timestamp=timestamp,
                close=market_data["close"],
                volume=market_data["volume"],
            )

            # Calculate indicators
            indicators = calculator.calculate_indicators(symbol, timestamp)

            if indicators:
                # Store for debug endpoint
                last_messages.append({"market_data": market_data, "indicators": indicators})
                logger.debug(f"Calculated indicators for {symbol}")
                return indicators

            return None

        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            return None

    # Start background task
    asyncio.create_task(kafka_handler.run(process_message))


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "technical_trend_analyzer"}


@app.get("/debug/last_messages")
async def debug_last_messages():
    """Return last N processed messages for debugging."""
    return {"count": len(last_messages), "messages": list(last_messages)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8002)

