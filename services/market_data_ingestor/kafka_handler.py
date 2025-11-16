"""
Kafka consumer/producer handler for market data ingestor.
"""
import asyncio
import json
import logging
from typing import Callable, Optional

from confluent_kafka import Consumer, Producer, KafkaError

logger = logging.getLogger(__name__)


class KafkaHandler:
    """Handles Kafka consume/produce operations."""

    def __init__(
        self,
        bootstrap_servers: str,
        input_topic: str,
        output_topic: str,
        group_id: str,
    ):
        self.bootstrap_servers = bootstrap_servers
        self.input_topic = input_topic
        self.output_topic = output_topic

        self.consumer = Consumer(
            {
                "bootstrap.servers": bootstrap_servers,
                "group.id": group_id,
                "auto.offset.reset": "earliest",
                "enable.auto.commit": True,
            }
        )

        self.producer = Producer({"bootstrap.servers": bootstrap_servers})

        logger.info(f"Kafka handler initialized: {input_topic} -> {output_topic}")

    def delivery_report(self, err, msg):
        """Kafka delivery callback."""
        if err:
            logger.error(f"Message delivery failed: {err}")
        else:
            logger.debug(f"Message delivered to {msg.topic()}")

    async def run(self, process_func: Callable):
        """
        Run the consumer loop.

        Args:
            process_func: Async function that processes raw data and returns normalized data
        """
        self.consumer.subscribe([self.input_topic])
        logger.info(f"Subscribed to {self.input_topic}")

        try:
            while True:
                # Poll with timeout
                msg = await asyncio.get_event_loop().run_in_executor(
                    None, self.consumer.poll, 1.0
                )

                if msg is None:
                    await asyncio.sleep(0.1)
                    continue

                if msg.error():
                    if msg.error().code() == KafkaError._PARTITION_EOF:
                        continue
                    else:
                        logger.error(f"Consumer error: {msg.error()}")
                        continue

                # Decode message
                try:
                    raw_data = json.loads(msg.value().decode("utf-8"))
                    logger.debug(f"Received message: {raw_data.get('symbol')}")

                    # Process the message
                    normalized = await process_func(raw_data)

                    if normalized:
                        # Publish normalized data
                        self.producer.produce(
                            self.output_topic,
                            key=normalized["symbol"].encode("utf-8"),
                            value=json.dumps(normalized).encode("utf-8"),
                            callback=self.delivery_report,
                        )
                        self.producer.poll(0)  # Trigger callbacks

                except json.JSONDecodeError as e:
                    logger.error(f"Failed to decode JSON: {e}")
                except Exception as e:
                    logger.error(f"Error processing message: {e}", exc_info=True)

        except Exception as e:
            logger.error(f"Fatal error in consumer loop: {e}", exc_info=True)
        finally:
            self.consumer.close()
            self.producer.flush()

