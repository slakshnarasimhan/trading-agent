#!/usr/bin/env python3
"""
Market data simulator that produces synthetic OHLCV candles for testing.
Publishes to Kafka topic 'market.raw'.
"""
import json
import os
import time
from datetime import datetime, timedelta
from typing import List
import random
import logging

from confluent_kafka import Producer

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "service": "simulator", "message": "%(message)s"}',
)
logger = logging.getLogger(__name__)


class MarketSimulator:
    """Generates realistic-looking market data for testing."""

    def __init__(self, symbols: List[str], kafka_bootstrap_servers: str):
        self.symbols = symbols
        self.producer = Producer({"bootstrap.servers": kafka_bootstrap_servers})
        self.topic = "market.raw"

        # Initialize price tracking for each symbol
        self.current_prices = {
            symbol: random.uniform(100, 500) for symbol in symbols
        }

        logger.info(f"Initialized simulator for symbols: {symbols}")

    def generate_candle(self, symbol: str, timestamp: datetime) -> dict:
        """Generate a realistic 1-minute OHLCV candle."""
        current_price = self.current_prices[symbol]

        # Random walk with mean reversion
        drift = random.uniform(-0.02, 0.02)
        volatility = random.uniform(0.005, 0.015)

        open_price = current_price
        close_price = current_price * (1 + drift + random.gauss(0, volatility))

        # High and low relative to open/close
        high_price = max(open_price, close_price) * (1 + random.uniform(0, 0.01))
        low_price = min(open_price, close_price) * (1 - random.uniform(0, 0.01))

        volume = random.uniform(10000, 1000000)

        # Update current price for next candle
        self.current_prices[symbol] = close_price

        return {
            "symbol": symbol,
            "timestamp": timestamp.isoformat() + "Z",
            "open": round(open_price, 2),
            "high": round(high_price, 2),
            "low": round(low_price, 2),
            "close": round(close_price, 2),
            "volume": round(volume, 0),
            "source": "simulator",
        }

    def delivery_report(self, err, msg):
        """Kafka delivery callback."""
        if err:
            logger.error(f"Message delivery failed: {err}")
        else:
            logger.debug(f"Message delivered to {msg.topic()} [{msg.partition()}]")

    def run(self, duration_minutes: int = 10, speed_multiplier: int = 10):
        """
        Run simulator for specified duration.

        Args:
            duration_minutes: How many minutes of simulated time to generate
            speed_multiplier: How much faster than real-time (10 = 10x faster)
        """
        logger.info(f"Starting simulation for {duration_minutes} minutes at {speed_multiplier}x speed")

        start_time = datetime.utcnow()
        simulated_time = start_time

        total_candles = duration_minutes * len(self.symbols)
        candles_sent = 0

        try:
            for minute in range(duration_minutes):
                for symbol in self.symbols:
                    candle = self.generate_candle(symbol, simulated_time)

                    # Publish to Kafka
                    self.producer.produce(
                        self.topic,
                        key=symbol.encode("utf-8"),
                        value=json.dumps(candle).encode("utf-8"),
                        callback=self.delivery_report,
                    )

                    candles_sent += 1

                    if candles_sent % 10 == 0:
                        logger.info(f"Published {candles_sent}/{total_candles} candles")

                # Flush every minute
                self.producer.flush()

                # Advance simulated time by 1 minute
                simulated_time += timedelta(minutes=1)

                # Sleep to control speed (real seconds = simulated seconds / speed_multiplier)
                time.sleep(60 / speed_multiplier)

            # Final flush
            self.producer.flush()

            logger.info(f"Simulation complete. Published {candles_sent} candles.")

        except KeyboardInterrupt:
            logger.info("Simulation interrupted by user")
        except Exception as e:
            logger.error(f"Simulation error: {e}", exc_info=True)
        finally:
            self.producer.flush()


def main():
    # Configuration from environment
    kafka_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    symbols_str = os.getenv("SYMBOLS", "AAPL,TSLA,RELI")
    symbols = [s.strip() for s in symbols_str.split(",")]
    duration = int(os.getenv("SIMULATION_DURATION_MINUTES", "10"))
    speed = int(os.getenv("SIMULATION_SPEED", "10"))

    # Wait for Kafka to be ready
    logger.info("Waiting for Kafka to be ready...")
    time.sleep(10)

    simulator = MarketSimulator(symbols, kafka_servers)
    simulator.run(duration_minutes=duration, speed_multiplier=speed)


if __name__ == "__main__":
    main()

