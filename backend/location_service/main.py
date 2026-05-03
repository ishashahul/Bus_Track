"""
Location Service — GPS ingest from MQTT, store in Redis, broadcast via pub/sub.
Entry point that orchestrates the MQTT consumer and broadcast loop.
"""
import asyncio
import logging
import os
import sys
import threading

from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.location_service.mqtt.consumer import MQTTConsumer
from backend.location_service.redis_provider.store import RedisLocationStore
from backend.location_service.broadcast.ws_broadcast import WebSocketBroadcaster

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("location_service")


async def main():
    """Start the location service — MQTT consumer + Redis store + WS broadcaster."""
    logger.info("🛰️  Location Service starting...")

    # Initialize components
    redis_store = RedisLocationStore(
        redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        sqlite_path="database/pytransit_dev.db",
    )
    await redis_store.connect()

    broadcaster = WebSocketBroadcaster(
        redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    )
    await broadcaster.connect()

    loop = asyncio.get_running_loop()
    mqtt_consumer = MQTTConsumer(
        broker_host=os.getenv("MQTT_BROKER_HOST", "localhost"),
        broker_port=int(os.getenv("MQTT_BROKER_PORT", "1883")),
        topic=os.getenv("MQTT_TOPIC_GPS", "pytransit/gps/+"),
        redis_store=redis_store,
        broadcaster=broadcaster,
        loop=loop,
    )

    # Run MQTT in a separate thread (paho-mqtt is blocking)
    mqtt_thread = threading.Thread(target=mqtt_consumer.start, daemon=True)
    mqtt_thread.start()

    logger.info("✅ Location Service running — listening for GPS data")

    # Keep the async event loop alive for the broadcaster
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("🛑 Location Service shutting down...")
        mqtt_consumer.stop()
        await redis_store.close()
        await broadcaster.close()


if __name__ == "__main__":
    asyncio.run(main())
