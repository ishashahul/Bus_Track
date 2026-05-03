"""
Route router — public endpoints for routes and stops.
"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.gateway.core.dependencies import get_current_user, get_db

router = APIRouter(prefix="/routes", tags=["Routes & Stops"])


@router.get("/")
async def list_routes(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """List all active routes."""
    result = await db.execute(
        text(
            "SELECT id, name, description, route_code, color, is_active "
            "FROM routes WHERE is_active = true ORDER BY name"
        )
    )
    rows = result.fetchall()
    return {
        "routes": [
            {
                "id": r[0],
                "name": r[1],
                "description": r[2],
                "route_code": r[3],
                "color": r[4],
                "is_active": r[5],
            }
            for r in rows
        ],
        "total": len(rows),
    }


@router.get("/{route_id}")
async def get_route(
    route_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """Get a single route by ID."""
    result = await db.execute(
        text(
            "SELECT id, name, description, route_code, color, is_active "
            "FROM routes WHERE id = :id"
        ),
        {"id": route_id},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Route not found")

    return {
        "id": row[0],
        "name": row[1],
        "description": row[2],
        "route_code": row[3],
        "color": row[4],
        "is_active": row[5],
    }


@router.get("/{route_id}/stops")
async def get_route_stops(
    route_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """Get all stops for a route, ordered by sequence."""
    # Verify route exists
    route_check = await db.execute(
        text("SELECT id, name FROM routes WHERE id = :id"), {"id": route_id}
    )
    route = route_check.fetchone()
    if not route:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Route not found")

    result = await db.execute(
        text(
            "SELECT id, name, latitude, longitude, sequence_order, avg_dwell_seconds "
            "FROM stops WHERE route_id = :route_id ORDER BY sequence_order"
        ),
        {"route_id": route_id},
    )
    rows = result.fetchall()
    return {
        "route_id": route[0],
        "route_name": route[1],
        "stops": [
            {
                "id": r[0],
                "name": r[1],
                "latitude": r[2],
                "longitude": r[3],
                "sequence_order": r[4],
                "avg_dwell_seconds": r[5],
            }
            for r in rows
        ],
        "total": len(rows),
    }
