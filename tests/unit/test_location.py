"""
Unit tests for the Redis location store.
"""
import os
import sys
import pytest
import asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


class TestRedisLocationStore:
    """Test Redis location store operations (requires running Redis)."""

    @pytest.fixture
    def store(self):
        from backend.location_service.redis.store import RedisLocationStore
        return RedisLocationStore(redis_url="redis://localhost:6379/15")  # Use DB 15 for tests

    @pytest.mark.asyncio
    async def test_update_and_get_position(self, store):
        """Test writing and reading a bus position."""
        await store.connect()
        try:
            await store.update_position(
                bus_id="TEST-001",
                latitude=12.9716,
                longitude=77.5946,
                speed=25.5,
                heading=180.0,
                route_id=1,
                bus_number="Test Bus",
            )

            position = await store.get_position("TEST-001")
            assert position is not None
            assert float(position["latitude"]) == 12.9716
            assert float(position["longitude"]) == 77.5946
            assert float(position["speed"]) == 25.5
            assert position["bus_number"] == "Test Bus"

            # Cleanup
            await store.remove_position("TEST-001")
        finally:
            await store.close()

    @pytest.mark.asyncio
    async def test_get_nonexistent_position(self, store):
        """Test reading a position that doesn't exist."""
        await store.connect()
        try:
            position = await store.get_position("NONEXISTENT-BUS")
            assert position is None
        finally:
            await store.close()

    @pytest.mark.asyncio
    async def test_get_all_positions(self, store):
        """Test fetching all active bus positions."""
        await store.connect()
        try:
            # Write two positions
            await store.update_position(bus_id="TEST-A", latitude=12.97, longitude=77.59)
            await store.update_position(bus_id="TEST-B", latitude=12.98, longitude=77.60)

            positions = await store.get_all_positions()
            test_positions = [p for p in positions if p["bus_id"].startswith("TEST-")]
            assert len(test_positions) >= 2

            # Cleanup
            await store.remove_position("TEST-A")
            await store.remove_position("TEST-B")
        finally:
            await store.close()

    @pytest.mark.asyncio
    async def test_remove_position(self, store):
        """Test removing a bus position."""
        await store.connect()
        try:
            await store.update_position(bus_id="TEST-DEL", latitude=12.0, longitude=77.0)
            await store.remove_position("TEST-DEL")
            position = await store.get_position("TEST-DEL")
            assert position is None
        finally:
            await store.close()
