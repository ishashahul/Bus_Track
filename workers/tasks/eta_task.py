"""
ETA recalculation task — fetches all active buses, predicts ETA for upcoming stops,
and caches results in Redis.
"""
import json
import logging
import os
import sys

import redis

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from workers.celery_app import celery_app

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


@celery_app.task(name="workers.tasks.eta_task.recalculate_all_etas", bind=True)
def recalculate_all_etas(self):
    """
    Periodic task: recalculate ETAs for all active buses.
    1. Fetch all bus positions from Redis
    2. For each bus, predict ETA to next N stops using ML model
    3. Cache predictions in Redis
    """
    r = redis.from_url(REDIS_URL, decode_responses=True)

    # Find all active bus positions
    bus_keys = list(r.scan_iter("bus:*:position"))
    logger.info(f"🔄 Recalculating ETAs for {len(bus_keys)} active buses")

    updated = 0
    for key in bus_keys:
        try:
            bus_id = key.split(":")[1]
            position = r.hgetall(key)

            if not position:
                continue

            lat = float(position.get("latitude", 0))
            lng = float(position.get("longitude", 0))
            route_id = position.get("route_id")
            speed = float(position.get("speed", 0)) if position.get("speed") else None

            if not route_id:
                continue

            # Predict ETA using ML model
            try:
                from ml.predict import predict_eta

                etas = predict_eta(
                    bus_id=bus_id,
                    latitude=lat,
                    longitude=lng,
                    route_id=int(route_id),
                    speed=speed,
                )
            except ImportError:
                # ML model not available — use simple distance-based estimate
                etas = _fallback_eta(bus_id, lat, lng, int(route_id), speed, r)

            if etas:
                eta_data = {"route_id": int(route_id), "etas": etas}
                r.set(f"bus:{bus_id}:eta", json.dumps(eta_data), ex=120)
                updated += 1

        except Exception as e:
            logger.error(f"Error computing ETA for {key}: {e}")

    logger.info(f"✅ Updated ETAs for {updated}/{len(bus_keys)} buses")
    return {"updated": updated, "total": len(bus_keys)}


def _fallback_eta(bus_id, lat, lng, route_id, speed, redis_client):
    """Simple fallback ETA when ML model is not available."""
    import math
    from datetime import datetime, timedelta, timezone

    # Get stops for this route from a cached mapping
    stops_data = redis_client.get(f"route:{route_id}:stops")
    if not stops_data:
        return []

    stops = json.loads(stops_data)
    etas = []
    now = datetime.now(timezone.utc)

    avg_speed_kmh = speed if speed and speed > 0 else 25.0  # Default 25 km/h

    for stop in stops:
        # Haversine distance
        d_lat = math.radians(stop["latitude"] - lat)
        d_lng = math.radians(stop["longitude"] - lng)
        a = (
            math.sin(d_lat / 2) ** 2
            + math.cos(math.radians(lat))
            * math.cos(math.radians(stop["latitude"]))
            * math.sin(d_lng / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        distance_km = 6371 * c

        eta_minutes = (distance_km / avg_speed_kmh) * 60 if avg_speed_kmh > 0 else 999
        eta_arrival = now + timedelta(minutes=eta_minutes)

        etas.append({
            "bus_id": bus_id,
            "stop_id": stop["id"],
            "stop_name": stop["name"],
            "eta_minutes": round(eta_minutes, 1),
            "eta_arrival": eta_arrival.isoformat(),
            "confidence": 0.5,
            "distance_km": round(distance_km, 2),
        })

    return etas
