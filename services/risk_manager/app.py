"""
Risk Manager Service
Performs pre-trade risk checks on signals before execution.
"""
import asyncio
import json
import logging
import os
from collections import deque

from fastapi import FastAPI
from pydantic import BaseModel

from kafka_handler import KafkaHandler
from logic import RiskManager

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "service": "risk_manager", "message": "%(message)s"}',
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(title="Risk Manager", version="1.0.0")

# In-memory buffer for debug endpoint
last_messages = deque(maxlen=50)

# Risk manager
risk_manager = RiskManager(
    max_notional=float(os.getenv("MAX_NOTIONAL", "100000")),
    max_symbol_exposure=float(os.getenv("MAX_SYMBOL_EXPOSURE", "0.3")),
)


class HealthResponse(BaseModel):
    status: str
    service: str


@app.on_event("startup")
async def startup_event():
    """Start Kafka consumer in background."""
    logger.info("Starting Risk Manager service")

    kafka_handler = KafkaHandler(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
        input_topic="signals",
        output_topics={
            "approvals": "pretrade.approvals",
            "audit": "audit.events",
        },
        group_id=f"{os.getenv('KAFKA_GROUP_ID_PREFIX', 'trading-agent')}-riskmgr",
    )

    async def process_message(signal: dict):
        """Process incoming signal and perform risk checks."""
        try:
            # Perform risk checks
            approval = risk_manager.check_signal(signal)

            # Store for debug endpoint
            last_messages.append({"signal": signal, "approval": approval})

            if approval["approved"]:
                logger.info(
                    f"APPROVED signal {signal['signal_id']}: {signal['symbol']} {signal['side']} "
                    f"approved_size={approval['approved_size']}"
                )
            else:
                logger.warning(
                    f"REJECTED signal {signal['signal_id']}: {signal['symbol']} - "
                    f"reasons={approval['reasons']}"
                )

            # Create audit event
            audit_event = {
                "event_type": "risk_decision",
                "timestamp": approval["timestamp"],
                "signal_id": signal["signal_id"],
                "approved": approval["approved"],
                "reasons": approval.get("reasons", []),
            }

            return {"approvals": approval, "audit": audit_event}

        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            return None

    # Start background task
    asyncio.create_task(kafka_handler.run(process_message))


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "risk_manager"}


@app.get("/debug/last_messages")
async def debug_last_messages():
    """Return last N processed messages for debugging."""
    return {"count": len(last_messages), "messages": list(last_messages)}


@app.get("/positions")
async def get_positions():
    """Get current position tracking."""
    return risk_manager.get_positions()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8004)

