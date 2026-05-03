"""
Redis Location Store — write and read live bus positions.
Each bus position is stored as a Redis hash: bus:{bus_id}:position
TTL ensures stale data auto-expires.
"""
import logging
from datetime import datetime, timezone

import aiosqlite
import redis.asyncio as aioredis

logger = logging.getLogger("redis_store")

# Positions expire after 5 minutes of no updates
POSITION_TTL_SECONDS = 300


class RedisLocationStore:
    def __init__(self, redis_url: str, sqlite_path: str = "../../database/pytransit_dev.db"):
        self._redis_url = redis_url
        self._sqlite_path = sqlite_path
        self._redis: aioredis.Redis | None = None
        self._redis_connected = False

    async def connect(self):
        """Initialize the Redis connection."""
        try:
            self._redis = aioredis.from_url(
                self._redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=0.5,
            )
            await self._redis.ping()
            self._redis_connected = True
            logger.info("✅ Redis store connected")
        except Exception as e:
            logger.warning(f"⚠️ Redis connection failed, using SQLite fallback: {e}")
            self._redis_connected = False

    async def close(self):
        """Close the Redis connection."""
        if self._redis:
            await self._redis.close()

    async def update_position(
        self,
        bus_id: str,
        latitude: float,
        longitude: float,
        speed: float | None = None,
        heading: float | None = None,
        timestamp: str | None = None,
        route_id: int | None = None,
        bus_number: str | None = None,
        trip_id: int | None = None,
    ) -> None:
        """Write or update a bus's live position."""
        if self._redis_connected:
            try:
                key = f"bus:{bus_id}:position"
                data = {
                    "latitude": str(latitude),
                    "longitude": str(longitude),
                    "timestamp": timestamp or datetime.now(timezone.utc).isoformat(),
                }
                if speed is not None: data["speed"] = str(speed)
                if heading is not None: data["heading"] = str(heading)
                if route_id is not None: data["route_id"] = str(route_id)
                if bus_number is not None: data["bus_number"] = bus_number
                if trip_id is not None: data["trip_id"] = str(trip_id)

                await self._redis.hset(key, mapping=data)
                await self._redis.expire(key, POSITION_TTL_SECONDS)
                return
            except Exception as e:
                logger.error(f"Redis write failed: {e}")
                self._redis_connected = False

        # SQLite Fallback
        try:
            async with aiosqlite.connect(self._sqlite_path) as db:
                await db.execute(
                    """
                    INSERT INTO live_positions (bus_id, latitude, longitude, speed, heading, timestamp, route_id, bus_number, trip_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(bus_id) DO UPDATE SET
                        latitude=excluded.latitude,
                        longitude=excluded.longitude,
                        speed=excluded.speed,
                        heading=excluded.heading,
                        timestamp=excluded.timestamp,
                        route_id=excluded.route_id,
                        bus_number=excluded.bus_number,
                        trip_id=excluded.trip_id
                    """,
                    (bus_id, latitude, longitude, speed, heading, 
                     timestamp or datetime.now(timezone.utc).isoformat(),
                     route_id, bus_number, trip_id)
                )
                await db.commit()
        except Exception as e:
            logger.error(f"SQLite write failed: {e}")

    async def get_position(self, bus_id: str) -> dict | None:
        """Read a bus's current position from Redis."""
        key = f"bus:{bus_id}:position"
        data = await self._redis.hgetall(key)
        return data if data else None

    async def get_all_positions(self) -> list[dict]:
        """Read all active bus positions."""
        positions = []
        async for key in self._redis.scan_iter("bus:*:position"):
            data = await self._redis.hgetall(key)
            if data:
                bus_id = key.split(":")[1]
                data["bus_id"] = bus_id
                positions.append(data)
        return positions

    async def remove_position(self, bus_id: str) -> None:
        """Remove a bus's position (e.g., trip ended)."""
        await self._redis.delete(f"bus:{bus_id}:position")

    async def store_eta(self, bus_id: str, eta_data: dict, ttl: int = 120) -> None:
        """Cache ETA predictions for a bus."""
        import json
        await self._redis.set(
            f"bus:{bus_id}:eta",
            json.dumps(eta_data),
            ex=ttl,
        )
