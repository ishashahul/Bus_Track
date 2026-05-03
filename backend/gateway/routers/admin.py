"""
Admin router — protected CRUD endpoints for managing routes, stops, buses, and users.
"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.gateway.core.dependencies import get_db, require_admin

router = APIRouter(prefix="/admin", tags=["Admin"])


# ── Route Management ──


@router.post("/routes", status_code=status.HTTP_201_CREATED)
async def create_route(
    name: str,
    route_code: str,
    description: str = "",
    color: str = "#3B82F6",
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """Create a new bus route (admin only)."""
    result = await db.execute(
        text(
            "INSERT INTO routes (name, description, route_code, color) "
            "VALUES (:name, :description, :route_code, :color) "
            "RETURNING id, name, route_code, color"
        ),
        {"name": name, "description": description, "route_code": route_code, "color": color},
    )
    row = result.fetchone()
    return {"id": row[0], "name": row[1], "route_code": row[2], "color": row[3]}


@router.put("/routes/{route_id}")
async def update_route(
    route_id: int,
    name: str | None = None,
    description: str | None = None,
    is_active: bool | None = None,
    color: str | None = None,
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """Update route details (admin only)."""
    updates = []
    params = {"id": route_id}

    if name is not None:
        updates.append("name = :name")
        params["name"] = name
    if description is not None:
        updates.append("description = :description")
        params["description"] = description
    if is_active is not None:
        updates.append("is_active = :is_active")
        params["is_active"] = is_active
    if color is not None:
        updates.append("color = :color")
        params["color"] = color

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    query = f"UPDATE routes SET {', '.join(updates)} WHERE id = :id RETURNING id, name"
    result = await db.execute(text(query), params)
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Route not found")

    return {"id": row[0], "name": row[1], "message": "Route updated"}


@router.delete("/routes/{route_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_route(
    route_id: int,
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """Delete a route (admin only). Cascades to stops."""
    result = await db.execute(
        text("DELETE FROM routes WHERE id = :id RETURNING id"), {"id": route_id}
    )
    if not result.fetchone():
        raise HTTPException(status_code=404, detail="Route not found")


# ── Stop Management ──


@router.post("/stops", status_code=status.HTTP_201_CREATED)
async def create_stop(
    name: str,
    latitude: float,
    longitude: float,
    route_id: int,
    sequence_order: int,
    avg_dwell_seconds: int = 30,
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """Add a stop to a route (admin only)."""
    result = await db.execute(
        text(
            "INSERT INTO stops (name, latitude, longitude, route_id, sequence_order, avg_dwell_seconds) "
            "VALUES (:name, :lat, :lng, :route_id, :seq, :dwell) "
            "RETURNING id, name, sequence_order"
        ),
        {
            "name": name,
            "lat": latitude,
            "lng": longitude,
            "route_id": route_id,
            "seq": sequence_order,
            "dwell": avg_dwell_seconds,
        },
    )
    row = result.fetchone()
    return {"id": row[0], "name": row[1], "sequence_order": row[2]}


@router.delete("/stops/{stop_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_stop(
    stop_id: int,
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """Remove a stop (admin only)."""
    result = await db.execute(
        text("DELETE FROM stops WHERE id = :id RETURNING id"), {"id": stop_id}
    )
    if not result.fetchone():
        raise HTTPException(status_code=404, detail="Stop not found")


# ── User Management ──


@router.get("/users")
async def list_users(
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """List all users (admin only)."""
    result = await db.execute(
        text("SELECT id, email, full_name, role, is_active, created_at FROM users ORDER BY id")
    )
    rows = result.fetchall()
    return {
        "users": [
            {
                "id": r[0],
                "email": r[1],
                "full_name": r[2],
                "role": r[3],
                "is_active": r[4],
                "created_at": r[5].isoformat() if r[5] else None,
            }
            for r in rows
        ],
        "total": len(rows),
    }


@router.put("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """Deactivate a user account (admin only)."""
    result = await db.execute(
        text("UPDATE users SET is_active = false WHERE id = :id RETURNING id, email"),
        {"id": user_id},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": row[0], "email": row[1], "message": "User deactivated"}


# ── Bus / Driver Operations ──


@router.post("/buses", status_code=status.HTTP_201_CREATED)
async def create_bus(
    bus_number: str,
    license_plate: str | None = None,
    capacity: int = 50,
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    result = await db.execute(
        text(
            "INSERT INTO buses (bus_number, license_plate, capacity) "
            "VALUES (:bus_number, :license_plate, :capacity) "
            "RETURNING id, bus_number, license_plate, capacity, is_active"
        ),
        {
            "bus_number": bus_number,
            "license_plate": license_plate,
            "capacity": capacity,
        },
    )
    row = result.fetchone()
    return {
        "id": row[0],
        "bus_number": row[1],
        "license_plate": row[2],
        "capacity": row[3],
        "is_active": row[4],
    }


@router.get("/buses")
async def list_buses(
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    result = await db.execute(
        text(
            "SELECT id, bus_number, license_plate, capacity, is_active, created_at "
            "FROM buses ORDER BY id"
        )
    )
    rows = result.fetchall()
    return {
        "buses": [
            {
                "id": r[0],
                "bus_number": r[1],
                "license_plate": r[2],
                "capacity": r[3],
                "is_active": r[4],
                "created_at": r[5].isoformat() if r[5] else None,
            }
            for r in rows
        ],
        "total": len(rows),
    }


@router.get("/drivers")
async def list_drivers(
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    result = await db.execute(
        text(
            "SELECT id, email, full_name, is_active, created_at "
            "FROM users WHERE role = 'driver' ORDER BY id"
        )
    )
    rows = result.fetchall()
    return {
        "drivers": [
            {
                "id": r[0],
                "email": r[1],
                "full_name": r[2],
                "is_active": r[3],
                "created_at": r[4].isoformat() if r[4] else None,
            }
            for r in rows
        ],
        "total": len(rows),
    }


@router.post("/assignments", status_code=status.HTTP_201_CREATED)
async def assign_driver(
    driver_id: int,
    bus_id: int,
    route_id: int,
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    await db.execute(
        text("UPDATE driver_assignments SET is_active = false WHERE driver_id = :driver_id"),
        {"driver_id": driver_id},
    )
    result = await db.execute(
        text(
            "INSERT INTO driver_assignments (driver_id, bus_id, route_id, is_active) "
            "VALUES (:driver_id, :bus_id, :route_id, true) "
            "RETURNING id, assigned_at"
        ),
        {"driver_id": driver_id, "bus_id": bus_id, "route_id": route_id},
    )
    row = result.fetchone()
    return {"id": row[0], "assigned_at": row[1], "message": "Driver assigned"}


@router.get("/assignments")
async def list_assignments(
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    result = await db.execute(
        text(
            "SELECT da.id, da.driver_id, u.full_name, da.bus_id, b.bus_number, "
            "da.route_id, r.name, da.is_active, da.assigned_at "
            "FROM driver_assignments da "
            "JOIN users u ON u.id = da.driver_id "
            "JOIN buses b ON b.id = da.bus_id "
            "JOIN routes r ON r.id = da.route_id "
            "ORDER BY da.assigned_at DESC"
        )
    )
    rows = result.fetchall()
    return {
        "assignments": [
            {
                "id": r[0],
                "driver_id": r[1],
                "driver_name": r[2],
                "bus_id": r[3],
                "bus_number": r[4],
                "route_id": r[5],
                "route_name": r[6],
                "is_active": r[7],
                "assigned_at": r[8].isoformat() if r[8] else None,
            }
            for r in rows
        ],
        "total": len(rows),
    }


# ── Safety / Notifications ──


@router.get("/incidents")
async def list_incidents(
    status_filter: str | None = None,
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    if status_filter:
        result = await db.execute(
            text(
                "SELECT id, incident_type, status, severity, title, description, created_at, resolved_at "
                "FROM incident_reports WHERE status = :status ORDER BY created_at DESC"
            ),
            {"status": status_filter},
        )
    else:
        result = await db.execute(
            text(
                "SELECT id, incident_type, status, severity, title, description, created_at, resolved_at "
                "FROM incident_reports ORDER BY created_at DESC"
            )
        )
    rows = result.fetchall()
    return {
        "incidents": [
            {
                "id": r[0],
                "incident_type": r[1],
                "status": r[2],
                "severity": r[3],
                "title": r[4],
                "description": r[5],
                "created_at": r[6].isoformat() if r[6] else None,
                "resolved_at": r[7].isoformat() if r[7] else None,
            }
            for r in rows
        ],
        "total": len(rows),
    }


@router.put("/incidents/{incident_id}/resolve")
async def resolve_incident(
    incident_id: int,
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    result = await db.execute(
        text(
            "UPDATE incident_reports SET status = 'resolved', resolved_at = CURRENT_TIMESTAMP "
            "WHERE id = :incident_id "
            "RETURNING id, status, resolved_at"
        ),
        {"incident_id": incident_id},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Incident not found")
    return {"id": row[0], "status": row[1], "resolved_at": row[2]}


@router.post("/notifications", status_code=status.HTTP_201_CREATED)
async def create_notification(
    title: str,
    message: str,
    notification_type: str = "admin_broadcast",
    priority: str = "normal",
    route_id: int | None = None,
    bus_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    result = await db.execute(
        text(
            "INSERT INTO notifications (type, priority, title, message, route_id, bus_id) "
            "VALUES (:type, :priority, :title, :message, :route_id, :bus_id) "
            "RETURNING id, created_at"
        ),
        {
            "type": notification_type,
            "priority": priority,
            "title": title,
            "message": message,
            "route_id": route_id,
            "bus_id": bus_id,
        },
    )
    row = result.fetchone()
    return {"id": row[0], "created_at": row[1], "message": "Notification created"}


@router.get("/notifications")
async def list_notifications(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    result = await db.execute(
        text(
            "SELECT id, type, priority, title, message, route_id, bus_id, incident_id, created_at "
            "FROM notifications ORDER BY created_at DESC LIMIT :limit"
        ),
        {"limit": limit},
    )
    rows = result.fetchall()
    return {
        "notifications": [
            {
                "id": r[0],
                "type": r[1],
                "priority": r[2],
                "title": r[3],
                "message": r[4],
                "route_id": r[5],
                "bus_id": r[6],
                "incident_id": r[7],
                "created_at": r[8].isoformat() if r[8] else None,
            }
            for r in rows
        ],
        "total": len(rows),
    }
