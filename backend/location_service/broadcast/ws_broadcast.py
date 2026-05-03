"""
WebSocket Broadcaster — publishes position updates to the gateway
via Redis pub/sub, which the gateway then relays to connected clients.
"""
import json
import logging

import redis.asyncio as aioredis

logger = logging.getLogger("ws_broadcast")

# Redis pub/sub channel for position updates
CHANNEL_BUS_POSITIONS = "pytransit:bus_positions"
CHANNEL_NOTIFICATIONS = "pytransit:notifications"


class WebSocketBroadcaster:
    def __init__(self, redis_url: str):
        self._redis_url = redis_url
        self._redis: aioredis.Redis | None = None
        self._connected = False

    async def connect(self):
        """Initialize Redis connection for pub/sub."""
        try:
            self._redis = aioredis.from_url(
                self._redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=0.5,
            )
            await self._redis.ping()
            self._connected = True
            logger.info("✅ WebSocket broadcaster connected to Redis pub/sub")
        except Exception as e:
            logger.warning(f"⚠️ Broadcaster Redis connection failed: {e}")
            self._connected = False

    async def close(self):
        if self._redis:
            await self._redis.close()

    async def publish_position(self, bus_id: str, payload: dict) -> None:
        """Publish a position update to Redis pub/sub for the gateway to relay."""
        if not self._connected:
            return
        try:
            message = {
                "type": "position_update",
                "bus_id": bus_id,
                "latitude": payload.get("lat"),
                "longitude": payload.get("lng"),
                "speed": payload.get("speed"),
                "heading": payload.get("heading"),
                "timestamp": payload.get("timestamp"),
                "route_id": payload.get("route_id"),
            }
            await self._redis.publish(CHANNEL_BUS_POSITIONS, json.dumps(message))
            logger.debug(f"📡 Published position for bus {bus_id}")
        except Exception as e:
            logger.error(f"Failed to publish position: {e}")
            self._connected = False

    async def publish_notification(self, notification: dict) -> None:
        """Publish a notification event to Redis pub/sub."""
        await self._redis.publish(CHANNEL_NOTIFICATIONS, json.dumps(notification))
        logger.info(f"🔔 Published notification: {notification.get('type')}")
