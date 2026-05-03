"""
Arrival Alert Trigger — fires when a bus is within proximity of a stop.
"""
import json
import logging
import math

import redis.asyncio as aioredis

logger = logging.getLogger("arrival_trigger")

# Alert when bus is within this distance of a stop (km)
PROXIMITY_THRESHOLD_KM = 0.3  # 300 meters


class ArrivalAlertTrigger:
    def __init__(self, redis_url: str, dispatcher):
        self._redis_url = redis_url
        self._dispatcher = dispatcher
        self._redis: aioredis.Redis | None = None
        self._alerted: set[str] = set()  # Tracks bus:stop pairs already alerted

    async def _get_redis(self):
        if self._redis is None:
            self._redis = aioredis.from_url(
                self._redis_url, encoding="utf-8", decode_responses=True
            )
        return self._redis

    async def evaluate(self, position_data: dict):
        """Check if a bus is nearing any stop on its route."""
        bus_id = position_data.get("bus_id")
        route_id = position_data.get("route_id")
        lat = position_data.get("latitude")
        lng = position_data.get("longitude")

        if not all([bus_id, route_id, lat, lng]):
            return

        r = await self._get_redis()

        # Get stops for this route
        stops_data = await r.get(f"route:{route_id}:stops")
        if not stops_data:
            return

        stops = json.loads(stops_data)

        for stop in stops:
            alert_key = f"{bus_id}:{stop['id']}"

            # Skip if already alerted for this bus+stop combo
            if alert_key in self._alerted:
                continue

            distance = self._haversine(lat, lng, stop["latitude"], stop["longitude"])

            if distance <= PROXIMITY_THRESHOLD_KM:
                eta_minutes = max(0.5, (distance / 20) * 60)  # Rough ETA at ~20 km/h

                await self._dispatcher.send_arrival_alert(
                    bus_id=bus_id,
                    stop_id=stop["id"],
                    stop_name=stop["name"],
                    route_id=int(route_id),
                    eta_minutes=eta_minutes,
                )

                self._alerted.add(alert_key)

                # Clean up alert after bus passes (remove after 5 min)
                await r.set(f"arrival_alert:{alert_key}", "1", ex=300)

    @staticmethod
    def _haversine(lat1, lng1, lat2, lng2) -> float:
        """Calculate distance between two GPS points in kilometers."""
        d_lat = math.radians(lat2 - lat1)
        d_lng = math.radians(lng2 - lng1)
        a = (
            math.sin(d_lat / 2) ** 2
            + math.cos(math.radians(lat1))
            * math.cos(math.radians(lat2))
            * math.sin(d_lng / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return 6371 * c
