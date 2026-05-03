"""
Notification Dispatcher — sends alerts to passengers via Redis pub/sub
which the gateway WebSocket manager picks up and broadcasts.
"""
import json
import logging
from datetime import datetime, timezone

import redis.asyncio as aioredis

logger = logging.getLogger("notification_dispatcher")


class NotificationDispatcher:
    """Dispatches notifications through Redis pub/sub to the gateway."""

    def __init__(self, redis_url: str, notification_channel: str = "pytransit:notifications"):
        self._redis_url = redis_url
        self._channel = notification_channel
        self._redis: aioredis.Redis | None = None

    async def connect(self):
        self._redis = aioredis.from_url(
            self._redis_url, encoding="utf-8", decode_responses=True
        )
        logger.info("✅ Notification dispatcher connected")

    async def close(self):
        if self._redis:
            await self._redis.close()

    async def send_arrival_alert(
        self,
        bus_id: str,
        stop_id: int,
        stop_name: str,
        route_id: int,
        eta_minutes: float,
    ):
        """Send an arrival notification — bus is approaching a stop."""
        notification = {
            "type": "arrival_alert",
            "bus_id": bus_id,
            "stop_id": stop_id,
            "stop_name": stop_name,
            "route_id": route_id,
            "eta_minutes": eta_minutes,
            "message": f"Bus {bus_id} arriving at {stop_name} in ~{eta_minutes:.0f} min",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "priority": "normal",
        }
        await self._publish(notification)
        logger.info(f"🔔 Arrival alert: {notification['message']}")

    async def send_delay_alert(
        self,
        bus_id: str,
        route_id: int,
        route_name: str,
        delay_minutes: float,
        reason: str = "traffic",
    ):
        """Send a delay notification — bus is running behind schedule."""
        notification = {
            "type": "delay_alert",
            "bus_id": bus_id,
            "route_id": route_id,
            "route_name": route_name,
            "delay_minutes": delay_minutes,
            "reason": reason,
            "message": f"Bus {bus_id} on {route_name} delayed by ~{delay_minutes:.0f} min ({reason})",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "priority": "high" if delay_minutes > 10 else "normal",
        }
        await self._publish(notification)
        logger.info(f"⚠️ Delay alert: {notification['message']}")

    async def _publish(self, notification: dict):
        """Publish notification to Redis pub/sub."""
        if self._redis:
            await self._redis.publish(self._channel, json.dumps(notification))

            # Also store in list for history
            await self._redis.lpush(
                "pytransit:notification_history",
                json.dumps(notification),
            )
            await self._redis.ltrim("pytransit:notification_history", 0, 999)  # Keep last 1000
