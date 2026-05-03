"""Pydantic schemas for bus operations."""
from datetime import datetime

from pydantic import BaseModel


class BusPosition(BaseModel):
    bus_id: str
    latitude: float
    longitude: float
    speed: float | None = None
    heading: float | None = None
    timestamp: datetime
    route_id: int | None = None


class BusStatus(BaseModel):
    bus_id: str
    bus_number: str
    is_active: bool
    current_position: BusPosition | None = None
    current_route: str | None = None
    current_trip_id: int | None = None


class BusListResponse(BaseModel):
    buses: list[BusStatus]
    total: int
