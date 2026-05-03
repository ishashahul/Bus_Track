"""
PyTransit Gateway — FastAPI application entry point.
Central API gateway that all clients communicate with.
"""
import logging
import os
import sys
from contextlib import asynccontextmanager

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from backend.gateway.core.config import get_settings
from backend.gateway.middleware.auth_middleware import AuthMiddleware
from backend.gateway.middleware.rate_limiter import setup_rate_limiter
from backend.gateway.routers import admin, auth, bus, driver, route
from backend.gateway.websocket.redis_relay import RedisWebSocketRelay
from backend.gateway.websocket.ws_manager import manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup and shutdown events."""
    logger.info("🚍 PyTransit Gateway starting...")
    settings = get_settings()
    logger.info(f"   Debug mode: {settings.debug}")
    logger.info(f"   Database: {settings.database_url[:30]}...")
    
    relay = RedisWebSocketRelay(settings.redis_url)
    try:
        await relay.start()
        logger.info("✅ Redis WebSocket relay started")
    except Exception as e:
        logger.warning(f"⚠️ Redis WebSocket relay failed to start: {e}")
        
    app.state.redis_ws_relay = relay
    yield
    try:
        await app.state.redis_ws_relay.stop()
    except Exception:
        pass
    logger.info("🛑 PyTransit Gateway shutting down...")


app = FastAPI(
    title="PyTransit API Gateway",
    description="Real-time GPS-driven public transport intelligence platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Middleware ──
settings = get_settings()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(AuthMiddleware)
setup_rate_limiter(app)

# ── Routers ──
app.include_router(auth.router, prefix="/api/v1")
app.include_router(bus.router, prefix="/api/v1")
app.include_router(route.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.include_router(driver.router, prefix="/api/v1")


# ── Health check ──
@app.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "healthy",
        "service": "PyTransit Gateway",
        "version": "1.0.0",
        "ws_connections": manager.active_count,
    }


# ── WebSocket endpoint ──
@app.websocket("/ws/bus/{room}")
async def websocket_bus_updates(websocket: WebSocket, room: str):
    """
    WebSocket endpoint for live bus position updates.
    Clients connect to a room (e.g., route ID) to receive relevant updates.
    """
    await manager.connect(websocket, room)
    try:
        while True:
            # Keep connection alive — listen for client messages
            data = await websocket.receive_text()
            # Echo back or handle client commands
            if data == "ping":
                await manager.send_personal({"type": "pong"}, websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket, room)


@app.websocket("/ws/notifications")
async def websocket_notifications(websocket: WebSocket):
    """
    WebSocket endpoint for push notifications (arrival alerts, delays).
    """
    await manager.connect(websocket, "notifications")
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, "notifications")
