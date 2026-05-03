"""Pydantic schemas for driver operations."""
from datetime import datetime

from pydantic import BaseModel


class TripStartRequest(BaseModel):
    bus_id: int
    route_id: int


class TripResponse(BaseModel):
    id: int
    route_id: int
    bus_id: int | None
    driver_id: int | None
    status: str
    started_at: datetime | None
    ended_at: datetime | None


class AssignmentResponse(BaseModel):
    assignment_id: int
    bus_id: int
    bus_number: str
    route_id: int
    route_name: str
    assigned_at: datetime
    is_active: bool


class AttendanceRequest(BaseModel):
    trip_id: int
    student_ref: str
    stop_id: int | None = None
    boarding_status: str = "boarded"


class IncidentRequest(BaseModel):
    trip_id: int | None = None
    bus_id: int | None = None
    title: str
    description: str = ""
    latitude: float | None = None
    longitude: float | None = None


class IncidentResponse(BaseModel):
    id: int
    incident_type: str
    title: str
    status: str
    severity: str
    created_at: datetime
