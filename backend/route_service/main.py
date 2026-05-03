"""
Route Service — standalone FastAPI service for route and stop management.
Communicates with PostgreSQL via SQLAlchemy async.
"""
import os
import sys
import logging

from fastapi import FastAPI
from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.route_service.api.routes import router as routes_router
from backend.route_service.api.stops import router as stops_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("route_service")

app = FastAPI(
    title="PyTransit Route Service",
    description="Route and stop management microservice",
    version="1.0.0",
)

app.include_router(routes_router, prefix="/api")
app.include_router(stops_router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "Route Service"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.route_service.main:app",
        host=os.getenv("ROUTE_SERVICE_HOST", "0.0.0.0"),
        port=int(os.getenv("ROUTE_SERVICE_PORT", "8002")),
        reload=True,
    )
