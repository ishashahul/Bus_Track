"""Pydantic schemas for ETA operations."""
from datetime import datetime

from pydantic import BaseModel


class ETARequest(BaseModel):
    bus_id: str
    stop_id: int
    route_id: int


class ETAResponse(BaseModel):
    bus_id: str
    stop_id: int
    stop_name: str
    eta_minutes: float
    eta_arrival: datetime
    confidence: float | None = None
    distance_km: float | None = None


class ETAListResponse(BaseModel):
    bus_id: str
    route_id: int
    etas: list[ETAResponse]
