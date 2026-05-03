"""
Routes API — CRUD endpoints for bus routes.
"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.route_service.db.session import get_session
from backend.route_service.models.route import Route

router = APIRouter(prefix="/routes", tags=["Routes"])


@router.get("/")
async def list_routes(
    db: Annotated[AsyncSession, Depends(get_session)],
    active_only: bool = True,
):
    """List all routes, optionally filtered by active status."""
    query = select(Route).order_by(Route.name)
    if active_only:
        query = query.where(Route.is_active == True)

    result = await db.execute(query)
    routes = result.scalars().all()
    return {
        "routes": [
            {
                "id": r.id,
                "name": r.name,
                "description": r.description,
                "route_code": r.route_code,
                "color": r.color,
                "is_active": r.is_active,
            }
            for r in routes
        ],
        "total": len(routes),
    }


@router.get("/{route_id}")
async def get_route(
    route_id: int,
    db: Annotated[AsyncSession, Depends(get_session)],
):
    """Get a single route by ID."""
    result = await db.execute(select(Route).where(Route.id == route_id))
    route = result.scalar_one_or_none()
    if not route:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Route not found")

    return {
        "id": route.id,
        "name": route.name,
        "description": route.description,
        "route_code": route.route_code,
        "color": route.color,
        "is_active": route.is_active,
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_route(
    name: str,
    route_code: str,
    description: str = "",
    color: str = "#3B82F6",
    db: AsyncSession = Depends(get_session),
):
    """Create a new route."""
    route = Route(name=name, route_code=route_code, description=description, color=color)
    db.add(route)
    await db.flush()
    return {"id": route.id, "name": route.name, "route_code": route.route_code}


@router.delete("/{route_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_route(
    route_id: int,
    db: AsyncSession = Depends(get_session),
):
    """Delete a route by ID."""
    result = await db.execute(select(Route).where(Route.id == route_id))
    route = result.scalar_one_or_none()
    if not route:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Route not found")
    await db.delete(route)
