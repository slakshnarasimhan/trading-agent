"""
Kafka consumer handler for monitoring agent (multi-topic).
"""
import asyncio
import json
import logging
from typing import Callable, List

from confluent_kafka import Consumer, KafkaError

logger = logging.getLogger(__name__)


class KafkaHandler:
    """Handles Kafka consume operations for multiple topics."""

    def __init__(
        self,
        bootstrap_servers: str,
        topics: List[str],
        group_id: str,
    ):
        self.bootstrap_servers = bootstrap_servers
        self.topics = topics

        self.consumer = Consumer(
            {
                "bootstrap.servers": bootstrap_servers,
                "group.id": group_id,
                "auto.offset.reset": "earliest",
                "enable.auto.commit": True,
            }
        )

        logger.info(f"Kafka handler initialized for topics: {topics}")

    async def run(self, process_func: Callable):
        """
        Run the consumer loop for multiple topics.

        Args:
            process_func: Async function that processes messages
                         Signature: async def process(topic: str, data: dict)
        """
        self.consumer.subscribe(self.topics)
        logger.info(f"Subscribed to {self.topics}")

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
                    topic = msg.topic()
                    data = json.loads(msg.value().decode("utf-8"))
                    logger.debug(f"Received message from {topic}")

                    # Process the message
                    await process_func(topic, data)

                except json.JSONDecodeError as e:
                    logger.error(f"Failed to decode JSON: {e}")
                except Exception as e:
                    logger.error(f"Error processing message: {e}", exc_info=True)

        except Exception as e:
            logger.error(f"Fatal error in consumer loop: {e}", exc_info=True)
        finally:
            self.consumer.close()

