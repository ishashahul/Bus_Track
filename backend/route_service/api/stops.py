"""
Stops API — CRUD endpoints for route stops.
"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.route_service.db.session import get_session
from backend.route_service.models.stop import Stop

router = APIRouter(prefix="/stops", tags=["Stops"])


@router.get("/route/{route_id}")
async def list_stops_for_route(
    route_id: int,
    db: Annotated[AsyncSession, Depends(get_session)],
):
    """List all stops for a given route, ordered by sequence."""
    result = await db.execute(
        select(Stop).where(Stop.route_id == route_id).order_by(Stop.sequence_order)
    )
    stops = result.scalars().all()
    return {
        "route_id": route_id,
        "stops": [
            {
                "id": s.id,
                "name": s.name,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "sequence_order": s.sequence_order,
                "avg_dwell_seconds": s.avg_dwell_seconds,
            }
            for s in stops
        ],
        "total": len(stops),
    }


@router.get("/{stop_id}")
async def get_stop(
    stop_id: int,
    db: Annotated[AsyncSession, Depends(get_session)],
):
    """Get a single stop by ID."""
    result = await db.execute(select(Stop).where(Stop.id == stop_id))
    stop = result.scalar_one_or_none()
    if not stop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stop not found")

    return {
        "id": stop.id,
        "name": stop.name,
        "latitude": stop.latitude,
        "longitude": stop.longitude,
        "route_id": stop.route_id,
        "sequence_order": stop.sequence_order,
        "avg_dwell_seconds": stop.avg_dwell_seconds,
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_stop(
    name: str,
    latitude: float,
    longitude: float,
    route_id: int,
    sequence_order: int,
    avg_dwell_seconds: int = 30,
    db: AsyncSession = Depends(get_session),
):
    """Add a stop to a route."""
    stop = Stop(
        name=name,
        latitude=latitude,
        longitude=longitude,
        route_id=route_id,
        sequence_order=sequence_order,
        avg_dwell_seconds=avg_dwell_seconds,
    )
    db.add(stop)
    await db.flush()
    return {"id": stop.id, "name": stop.name, "sequence_order": stop.sequence_order}


@router.delete("/{stop_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_stop(
    stop_id: int,
    db: AsyncSession = Depends(get_session),
):
    """Remove a stop."""
    result = await db.execute(select(Stop).where(Stop.id == stop_id))
    stop = result.scalar_one_or_none()
    if not stop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stop not found")
    await db.delete(stop)
