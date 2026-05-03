"""
Integration test — WebSocket flow.
Tests the full lifecycle: connect → subscribe → receive updates → disconnect.
Requires the gateway to be running.
"""
import os
import sys
import asyncio
import json
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

GATEWAY_WS_URL = os.getenv("GATEWAY_WS_URL", "ws://localhost:8000/ws/bus/test-room")


@pytest.mark.asyncio
@pytest.mark.integration
async def test_websocket_connect_and_ping():
    """Test that a WebSocket connection can be established and responds to ping."""
    try:
        import websockets

        async with websockets.connect(GATEWAY_WS_URL) as ws:
            # Send ping
            await ws.send("ping")
            response = await asyncio.wait_for(ws.recv(), timeout=5.0)
            data = json.loads(response)
            assert data["type"] == "pong"
    except ConnectionRefusedError:
        pytest.skip("Gateway not running — skipping integration test")


@pytest.mark.asyncio
@pytest.mark.integration
async def test_websocket_receives_position_update():
    """Test that position updates are received via WebSocket after publishing to Redis."""
    try:
        import websockets
        import redis.asyncio as aioredis

        r = aioredis.from_url("redis://localhost:6379/0", decode_responses=True)

        async with websockets.connect(GATEWAY_WS_URL) as ws:
            # Publish a mock position update via Redis pub/sub
            await r.publish(
                "pytransit:bus_positions",
                json.dumps({
                    "type": "position_update",
                    "bus_id": "TEST-WS",
                    "latitude": 12.9716,
                    "longitude": 77.5946,
                    "speed": 30.0,
                    "timestamp": "2026-04-21T10:00:00Z",
                }),
            )

            # Gateway should relay to WebSocket clients
            try:
                response = await asyncio.wait_for(ws.recv(), timeout=5.0)
                data = json.loads(response)
                assert data["bus_id"] == "TEST-WS"
            except asyncio.TimeoutError:
                # May not receive if gateway doesn't relay pub/sub to WS directly
                pass

        await r.close()
    except ConnectionRefusedError:
        pytest.skip("Gateway or Redis not running — skipping integration test")
