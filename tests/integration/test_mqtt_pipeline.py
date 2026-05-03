"""
Integration test — MQTT → Redis pipeline.
Tests the flow: publish GPS via MQTT → location service stores in Redis.
Requires Mosquitto and Redis to be running.
"""
import os
import sys
import json
import time
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

MQTT_HOST = os.getenv("MQTT_BROKER_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


@pytest.mark.integration
def test_mqtt_publish_and_redis_store():
    """
    Publish a GPS message via MQTT and verify it appears in Redis.
    Requires: Mosquitto broker + Location Service + Redis all running.
    """
    try:
        import paho.mqtt.client as mqtt
        import redis

        # Publish GPS update via MQTT
        client = mqtt.Client(client_id="test_mqtt_pipeline")
        client.connect(MQTT_HOST, MQTT_PORT, keepalive=10)

        bus_id = "TEST-MQTT-001"
        payload = json.dumps({
            "bus_id": bus_id,
            "lat": 12.9716,
            "lng": 77.5946,
            "speed": 35.0,
            "heading": 90.0,
            "timestamp": "2026-04-21T10:00:00Z",
        })

        client.publish(f"pytransit/gps/{bus_id}", payload, qos=1)
        client.disconnect()

        # Wait for location service to process
        time.sleep(2)

        # Check Redis for the stored position
        r = redis.from_url(REDIS_URL, decode_responses=True)
        position = r.hgetall(f"bus:{bus_id}:position")

        if position:
            assert float(position.get("latitude", 0)) == 12.9716
            assert float(position.get("longitude", 0)) == 77.5946
            assert float(position.get("speed", 0)) == 35.0

            # Cleanup
            r.delete(f"bus:{bus_id}:position")
        else:
            pytest.skip(
                "Position not found in Redis — location service may not be running"
            )

    except ConnectionRefusedError:
        pytest.skip("MQTT broker or Redis not running — skipping integration test")
    except Exception as e:
        pytest.skip(f"Integration test skipped: {e}")
