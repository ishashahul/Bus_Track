"""Driver router — trip lifecycle, assignments, attendance, and incidents."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.gateway.core.dependencies import get_current_user, get_db
from backend.gateway.schemas.driver import (
    AssignmentResponse,
    AttendanceRequest,
    IncidentRequest,
    IncidentResponse,
    TripResponse,
    TripStartRequest,
)

router = APIRouter(prefix="/driver", tags=["Driver"])


def _require_driver_role(current_user: dict) -> int:
    role = current_user.get("role")
    if role not in {"driver", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Driver access required",
        )

    user_id = current_user.get("sub")
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid user token")
    return int(user_id)


@router.get("/assignment", response_model=AssignmentResponse)
async def get_driver_assignment(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    driver_id = _require_driver_role(current_user)
    result = await db.execute(
        text(
            "SELECT da.id, b.id, b.bus_number, r.id, r.name, da.assigned_at, da.is_active "
            "FROM driver_assignments da "
            "JOIN buses b ON b.id = da.bus_id "
            "JOIN routes r ON r.id = da.route_id "
            "WHERE da.driver_id = :driver_id AND da.is_active = true "
            "ORDER BY da.assigned_at DESC LIMIT 1"
        ),
        {"driver_id": driver_id},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="No active assignment found")
    return AssignmentResponse(
        assignment_id=row[0],
        bus_id=row[1],
        bus_number=row[2],
        route_id=row[3],
        route_name=row[4],
        assigned_at=row[5],
        is_active=row[6],
    )


@router.post("/trips/start", response_model=TripResponse, status_code=status.HTTP_201_CREATED)
async def start_trip(
    body: TripStartRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    driver_id = _require_driver_role(current_user)
    result = await db.execute(
        text(
            "INSERT INTO trips (route_id, bus_id, driver_id, status, started_at) "
            "VALUES (:route_id, :bus_id, :driver_id, 'in_progress', CURRENT_TIMESTAMP) "
            "RETURNING id, route_id, bus_id, driver_id, status, started_at, ended_at"
        ),
        {"route_id": body.route_id, "bus_id": body.bus_id, "driver_id": driver_id},
    )
    row = result.fetchone()
    return TripResponse(
        id=row[0],
        route_id=row[1],
        bus_id=row[2],
        driver_id=row[3],
        status=row[4],
        started_at=row[5],
        ended_at=row[6],
    )


@router.post("/trips/{trip_id}/end", response_model=TripResponse)
async def end_trip(
    trip_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    driver_id = _require_driver_role(current_user)
    result = await db.execute(
        text(
            "UPDATE trips SET status = 'completed', ended_at = CURRENT_TIMESTAMP "
            "WHERE id = :trip_id AND driver_id = :driver_id "
            "RETURNING id, route_id, bus_id, driver_id, status, started_at, ended_at"
        ),
        {"trip_id": trip_id, "driver_id": driver_id},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Trip not found")
    return TripResponse(
        id=row[0],
        route_id=row[1],
        bus_id=row[2],
        driver_id=row[3],
        status=row[4],
        started_at=row[5],
        ended_at=row[6],
    )


@router.post("/attendance", status_code=status.HTTP_201_CREATED)
async def mark_attendance(
    body: AttendanceRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    _require_driver_role(current_user)
    result = await db.execute(
        text(
            "INSERT INTO attendance_logs (trip_id, stop_id, student_ref, boarding_status) "
            "VALUES (:trip_id, :stop_id, :student_ref, :boarding_status) "
            "RETURNING id, captured_at"
        ),
        {
            "trip_id": body.trip_id,
            "stop_id": body.stop_id,
            "student_ref": body.student_ref,
            "boarding_status": body.boarding_status,
        },
    )
    row = result.fetchone()
    return {"id": row[0], "captured_at": row[1]}


async def _create_incident(
    incident_type: str,
    body: IncidentRequest,
    db: AsyncSession,
    current_user: dict,
) -> IncidentResponse:
    driver_id = _require_driver_role(current_user)
    result = await db.execute(
        text(
            "INSERT INTO incident_reports "
            "(trip_id, driver_id, bus_id, incident_type, title, description, latitude, longitude) "
            "VALUES (:trip_id, :driver_id, :bus_id, :incident_type, :title, :description, :latitude, :longitude) "
            "RETURNING id, incident_type, title, status, severity, created_at"
        ),
        {
            "trip_id": body.trip_id,
            "driver_id": driver_id,
            "bus_id": body.bus_id,
            "incident_type": incident_type,
            "title": body.title,
            "description": body.description,
            "latitude": body.latitude,
            "longitude": body.longitude,
        },
    )
    row = result.fetchone()
    await db.execute(
        text(
            "INSERT INTO notifications (type, priority, title, message, bus_id, incident_id) "
            "VALUES (:type, :priority, :title, :message, :bus_id, :incident_id)"
        ),
        {
            "type": f"{incident_type}_alert",
            "priority": "critical" if incident_type == "sos" else "high",
            "title": body.title,
            "message": body.description or body.title,
            "bus_id": body.bus_id,
            "incident_id": row[0],
        },
    )
    return IncidentResponse(
        id=row[0],
        incident_type=row[1],
        title=row[2],
        status=row[3],
        severity=row[4],
        created_at=row[5],
    )


@router.post("/sos", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def create_sos_alert(
    body: IncidentRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    return await _create_incident("sos", body, db, current_user)


@router.post("/breakdown", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def create_breakdown_report(
    body: IncidentRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    return await _create_incident("breakdown", body, db, current_user)
