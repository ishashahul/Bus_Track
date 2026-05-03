"""
Bus router — live bus positions and ETA endpoints.
Reads from Redis (real-time state) and delegates ETA to Celery.
"""
import json
from datetime import datetime, timezone
from typing import Annotated

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, HTTPException, status

import aiosqlite
from backend.gateway.core.config import get_settings
from backend.gateway.core.dependencies import get_current_user, get_redis
from backend.gateway.schemas.bus import BusListResponse, BusPosition, BusStatus
from backend.gateway.schemas.eta import ETAListResponse, ETAResponse
from ml.predict import predict_eta

router = APIRouter(prefix="/bus", tags=["Bus Tracking"])


@router.get("/positions", response_model=BusListResponse)
async def get_all_bus_positions(
    r: Annotated[aioredis.Redis, Depends(get_redis)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """Get live positions of all active buses."""
    bus_keys = []
    try:
        async for key in r.scan_iter("bus:*:position"):
            bus_keys.append(key)
    except Exception:
        pass

    buses = []
    if bus_keys:
        for key in bus_keys:
            data = await r.hgetall(key)
            if data:
                bus_id = key.split(":")[1]
                position = BusPosition(
                    bus_id=bus_id,
                    latitude=float(data.get("latitude", 0)),
                    longitude=float(data.get("longitude", 0)),
                    speed=float(data["speed"]) if data.get("speed") else None,
                    heading=float(data["heading"]) if data.get("heading") else None,
                    timestamp=datetime.fromisoformat(
                        data.get("timestamp", datetime.now(timezone.utc).isoformat())
                    ),
                    route_id=int(data["route_id"]) if data.get("route_id") else None,
                )
                buses.append(
                    BusStatus(
                        bus_id=bus_id,
                        bus_number=data.get("bus_number", bus_id),
                        is_active=True,
                        current_position=position,
                        current_route=data.get("route_name"),
                        current_trip_id=int(data["trip_id"]) if data.get("trip_id") else None,
                    )
                )
    
    # SQLite Fallback if Redis is empty
    if not buses:
        settings = get_settings()
        db_path = settings.database_url.replace("sqlite+aiosqlite:///", "").replace("./", "")
        try:
            async with aiosqlite.connect(db_path) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute("SELECT * FROM live_positions") as cursor:
                    rows = await cursor.fetchall()
                    for row in rows:
                        position = BusPosition(
                            bus_id=row["bus_id"],
                            latitude=row["latitude"],
                            longitude=row["longitude"],
                            speed=row["speed"],
                            heading=row["heading"],
                            timestamp=datetime.fromisoformat(row["timestamp"]),
                            route_id=row["route_id"],
                        )
                        buses.append(
                            BusStatus(
                                bus_id=row["bus_id"],
                                bus_number=row["bus_number"] or row["bus_id"],
                                is_active=True,
                                current_position=position,
                                current_route=None, # TBD: join with routes
                                current_trip_id=row["trip_id"],
                            )
                        )
        except Exception as e:
            logger.error(f"Gateway SQLite fallback failed: {e}")

    return BusListResponse(buses=buses, total=len(buses))


@router.get("/{bus_id}/position", response_model=BusPosition)
async def get_bus_position(
    bus_id: str,
    r: Annotated[aioredis.Redis, Depends(get_redis)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """Get live position of a specific bus."""
    data = await r.hgetall(f"bus:{bus_id}:position")
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No live position data for bus {bus_id}",
        )

    return BusPosition(
        bus_id=bus_id,
        latitude=float(data["latitude"]),
        longitude=float(data["longitude"]),
        speed=float(data["speed"]) if data.get("speed") else None,
        heading=float(data["heading"]) if data.get("heading") else None,
        timestamp=datetime.fromisoformat(data["timestamp"]),
        route_id=int(data["route_id"]) if data.get("route_id") else None,
    )


@router.get("/{bus_id}/eta", response_model=ETAListResponse)
async def get_bus_eta(
    bus_id: str,
    r: Annotated[aioredis.Redis, Depends(get_redis)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    # 1. Try Redis cache
    try:
        eta_data = await r.get(f"bus:{bus_id}:eta")
        if eta_data:
            eta_list = json.loads(eta_data)
            etas = [ETAResponse(**eta) for eta in eta_list["etas"]]
            return ETAListResponse(
                bus_id=bus_id,
                route_id=eta_list.get("route_id", 0),
                etas=etas,
            )
    except Exception:
        pass

    # 2. Fallback: Calculate on-the-fly using ML model
    # Get current position from SQLite
    settings = get_settings()
    db_path = settings.database_url.replace("sqlite+aiosqlite:///", "").replace("./", "")
    try:
        async with aiosqlite.connect(db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT latitude, longitude, speed, route_id FROM live_positions WHERE bus_id = ?", 
                (bus_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if not row:
                    raise HTTPException(status_code=404, detail="Bus position not found for ETA calculation")
                
                # Call ML prediction
                predictions = predict_eta(
                    bus_id=bus_id,
                    latitude=row["latitude"],
                    longitude=row["longitude"],
                    route_id=row["route_id"],
                    speed=row["speed"],
                )
                
                etas = [ETAResponse(**p) for p in predictions]
                return ETAListResponse(
                    bus_id=bus_id,
                    route_id=row["route_id"],
                    etas=etas,
                )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"On-the-fly ETA calculation failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to calculate ETA")
