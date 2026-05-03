"""
WebSocket connection manager — handles passenger connections for live bus updates.
"""
import json
import logging
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections grouped by room (e.g., route_id).
    Supports broadcasting to all connections or to a specific room.
    """

    def __init__(self):
        # room_id -> set of WebSocket connections
        self._rooms: dict[str, set[WebSocket]] = {}
        # All active connections
        self._active: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket, room: str = "global") -> None:
        """Accept a WebSocket connection and add to a room."""
        await websocket.accept()
        self._active.add(websocket)
        if room not in self._rooms:
            self._rooms[room] = set()
        self._rooms[room].add(websocket)
        logger.info(f"WS connected: room={room}, total={len(self._active)}")

    def disconnect(self, websocket: WebSocket, room: str = "global") -> None:
        """Remove a WebSocket from its room and active set."""
        self._active.discard(websocket)
        if room in self._rooms:
            self._rooms[room].discard(websocket)
            if not self._rooms[room]:
                del self._rooms[room]
        logger.info(f"WS disconnected: room={room}, total={len(self._active)}")

    async def send_personal(self, message: Any, websocket: WebSocket) -> None:
        """Send a message to a single connection."""
        await websocket.send_json(message)

    async def broadcast(self, message: Any, room: str = "global") -> None:
        """Broadcast a message to all connections in a room."""
        if room not in self._rooms:
            return

        dead_connections = set()
        for ws in self._rooms[room]:
            try:
                await ws.send_json(message)
            except Exception:
                dead_connections.add(ws)

        # Clean up dead connections
        for ws in dead_connections:
            self.disconnect(ws, room)

    async def broadcast_all(self, message: Any) -> None:
        """Broadcast a message to ALL connected clients."""
        dead_connections = set()
        for ws in self._active:
            try:
                await ws.send_json(message)
            except Exception:
                dead_connections.add(ws)

        for ws in dead_connections:
            self._active.discard(ws)

    @property
    def active_count(self) -> int:
        return len(self._active)

    @property
    def rooms(self) -> list[str]:
        return list(self._rooms.keys())


# Singleton instance
manager = ConnectionManager()
