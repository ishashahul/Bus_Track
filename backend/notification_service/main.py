"""
Notification Service — listens for trigger events via Redis pub/sub
and pushes alerts to passengers through WebSocket connections.
No Firebase dependency — all notifications go through the gateway WebSocket.
"""
import asyncio
import json
import logging
import os
import sys

from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.notification_service.triggers.arrival_alert import ArrivalAlertTrigger
from backend.notification_service.triggers.delay_alert import DelayAlertTrigger
from backend.notification_service.client.websocket_client import NotificationDispatcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("notification_service")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


async def main():
    """Start notification service — listen for events and dispatch alerts."""
    logger.info("🔔 Notification Service starting...")

    dispatcher = NotificationDispatcher(
        redis_url=REDIS_URL,
        notification_channel="pytransit:notifications",
    )
    await dispatcher.connect()

    arrival_trigger = ArrivalAlertTrigger(redis_url=REDIS_URL, dispatcher=dispatcher)
    delay_trigger = DelayAlertTrigger(redis_url=REDIS_URL, dispatcher=dispatcher)

    # Subscribe to position updates to evaluate triggers
    import redis.asyncio as aioredis

    r = aioredis.from_url(REDIS_URL, decode_responses=True)
    pubsub = r.pubsub()
    await pubsub.subscribe("pytransit:bus_positions")

    logger.info("✅ Notification Service running — listening for events")

    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue

            try:
                data = json.loads(message["data"])

                # Evaluate triggers concurrently
                await asyncio.gather(
                    arrival_trigger.evaluate(data),
                    delay_trigger.evaluate(data),
                    return_exceptions=True,
                )
            except json.JSONDecodeError:
                logger.warning("Invalid JSON in bus position event")
            except Exception as e:
                logger.error(f"Error processing notification trigger: {e}")

    except KeyboardInterrupt:
        logger.info("🛑 Notification Service shutting down...")
    finally:
        await pubsub.unsubscribe()
        await r.close()
        await dispatcher.close()


if __name__ == "__main__":
    asyncio.run(main())
