"""
Redis pub/sub relay for gateway WebSocket broadcasts.
"""
import asyncio
import json
import logging

import redis.asyncio as aioredis

from backend.gateway.websocket.ws_manager import manager

logger = logging.getLogger(__name__)

BUS_CHANNEL = "pytransit:bus_positions"
NOTIFICATION_CHANNEL = "pytransit:notifications"


class RedisWebSocketRelay:
    """Subscribes to Redis channels and relays messages to WebSocket rooms."""

    def __init__(self, redis_url: str):
        self._redis_url = redis_url
        self._redis: aioredis.Redis | None = None
        self._pubsub: aioredis.client.PubSub | None = None
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        try:
            self._redis = aioredis.from_url(
                self._redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=0.5,
            )
            await self._redis.ping()
            self._pubsub = self._redis.pubsub()
            await self._pubsub.subscribe(BUS_CHANNEL, NOTIFICATION_CHANNEL)
            self._task = asyncio.create_task(self._listen_loop())
            logger.info("📡 Redis WS relay started")
        except Exception as e:
            logger.warning(f"⚠️ Failed to start Redis WS relay: {e}")
            raise

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

        if self._pubsub:
            await self._pubsub.unsubscribe(BUS_CHANNEL, NOTIFICATION_CHANNEL)
            await self._pubsub.close()
            self._pubsub = None

        if self._redis:
            await self._redis.close()
            self._redis = None
        logger.info("🛑 Redis WS relay stopped")

    async def _listen_loop(self) -> None:
        assert self._pubsub is not None

        while True:
            try:
                message = await self._pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=1.0,
                )
                if not message:
                    await asyncio.sleep(0.05)
                    continue
            except Exception as e:
                logger.error(f"Redis relay error: {e}")
                await asyncio.sleep(5)
                continue

            channel = message.get("channel")
            data = message.get("data")
            if not isinstance(data, str):
                continue

            try:
                payload = json.loads(data)
            except json.JSONDecodeError:
                logger.warning("Skipping invalid pub/sub payload on %s", channel)
                continue

            if channel == BUS_CHANNEL:
                await manager.broadcast(payload, room="global")
                route_id = payload.get("route_id")
                if route_id is not None:
                    await manager.broadcast(payload, room=str(route_id))
            elif channel == NOTIFICATION_CHANNEL:
                await manager.broadcast(payload, room="notifications")
