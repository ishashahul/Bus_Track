"""
Delay Alert Trigger — fires when a bus ETA exceeds scheduled time by a threshold.
"""
import json
import logging

import redis.asyncio as aioredis

logger = logging.getLogger("delay_trigger")

# Alert when delay exceeds this threshold (minutes)
DELAY_THRESHOLD_MINUTES = 5


class DelayAlertTrigger:
    def __init__(self, redis_url: str, dispatcher):
        self._redis_url = redis_url
        self._dispatcher = dispatcher
        self._redis: aioredis.Redis | None = None
        self._last_alert: dict[str, float] = {}  # bus_id -> last alerted delay

    async def _get_redis(self):
        if self._redis is None:
            self._redis = aioredis.from_url(
                self._redis_url, encoding="utf-8", decode_responses=True
            )
        return self._redis

    async def evaluate(self, position_data: dict):
        """Check if a bus is running behind schedule."""
        bus_id = position_data.get("bus_id")
        route_id = position_data.get("route_id")

        if not bus_id or not route_id:
            return

        r = await self._get_redis()

        # Get cached ETA data
        eta_data = await r.get(f"bus:{bus_id}:eta")
        if not eta_data:
            return

        eta_info = json.loads(eta_data)
        etas = eta_info.get("etas", [])

        for eta in etas:
            # Compare with scheduled (stored in Redis or DB)
            scheduled_key = f"schedule:{route_id}:stop:{eta.get('stop_id')}"
            scheduled_minutes = await r.get(scheduled_key)

            if scheduled_minutes is None:
                continue

            scheduled = float(scheduled_minutes)
            actual_eta = float(eta.get("eta_minutes", 0))
            delay = actual_eta - scheduled

            if delay >= DELAY_THRESHOLD_MINUTES:
                # Only alert if delay has increased significantly since last alert
                last_delay = self._last_alert.get(bus_id, 0)
                if delay - last_delay >= 2:  # Re-alert if 2+ more minutes behind
                    route_name = eta_info.get("route_name", f"Route {route_id}")

                    await self._dispatcher.send_delay_alert(
                        bus_id=bus_id,
                        route_id=int(route_id),
                        route_name=route_name,
                        delay_minutes=delay,
                        reason="traffic congestion" if delay < 15 else "significant delay",
                    )

                    self._last_alert[bus_id] = delay
                    break  # One alert per bus per evaluation cycle
