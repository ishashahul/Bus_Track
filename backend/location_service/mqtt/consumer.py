"""
MQTT Consumer — subscribes to GPS telemetry from driver apps via Mosquitto.
Topic pattern: pytransit/gps/{bus_id}
Payload: {"bus_id": "BT-001", "lat": 12.97, "lng": 77.59, "speed": 35.2, "heading": 180, "timestamp": "..."}
"""
import json
import logging
import asyncio

import paho.mqtt.client as mqtt

logger = logging.getLogger("mqtt_consumer")


class MQTTConsumer:
    def __init__(
        self,
        broker_host: str,
        broker_port: int,
        topic: str,
        redis_store,
        broadcaster,
        loop=None,
    ):
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.topic = topic
        self.redis_store = redis_store
        self.broadcaster = broadcaster
        self.loop = loop

        self._client = mqtt.Client(
            client_id="pytransit_location_service",
            protocol=mqtt.MQTTv311,
        )
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message
        self._client.on_disconnect = self._on_disconnect
        self._running = False

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logger.info(f"✅ Connected to MQTT broker at {self.broker_host}:{self.broker_port}")
            client.subscribe(self.topic)
            logger.info(f"📡 Subscribed to topic: {self.topic}")
        else:
            logger.error(f"❌ MQTT connection failed with code: {rc}")

    def _on_disconnect(self, client, userdata, rc):
        if rc != 0:
            logger.warning(f"⚠️ Unexpected MQTT disconnect (rc={rc}), will auto-reconnect")

    def _on_message(self, client, userdata, msg):
        """Handle incoming GPS message from a driver app."""
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            bus_id = payload.get("bus_id") or msg.topic.split("/")[-1]

            logger.debug(f"📍 GPS update: bus={bus_id}, lat={payload.get('lat')}, lng={payload.get('lng')}")

            # Schedule async operations on the event loop
            if self.loop and self.loop.is_running():
                self.loop.call_soon_threadsafe(
                    lambda: asyncio.create_task(self._process_location(bus_id, payload))
                )
            else:
                logger.warning("Event loop not available for GPS processing")

        except json.JSONDecodeError:
            logger.error(f"Invalid JSON payload on topic {msg.topic}")
        except Exception as e:
            logger.error(f"Error processing GPS message: {e}")

    async def _process_location(self, bus_id: str, payload: dict):
        """Store location in Redis and broadcast to WebSocket clients."""
        # Write to Redis
        await self.redis_store.update_position(
            bus_id=bus_id,
            latitude=payload.get("latitude") or payload.get("lat", 0),
            longitude=payload.get("longitude") or payload.get("lng", 0),
            speed=payload.get("speed"),
            heading=payload.get("heading"),
            timestamp=payload.get("timestamp"),
            route_id=payload.get("route_id"),
            bus_number=payload.get("bus_number"),
            trip_id=payload.get("trip_id"),
        )

        # Broadcast to WebSocket subscribers
        await self.broadcaster.publish_position(bus_id, payload)

    def start(self):
        """Start the MQTT client loop (blocking)."""
        self._running = True
        self._client.connect(self.broker_host, self.broker_port, keepalive=60)
        self._client.loop_forever()

    def stop(self):
        """Stop the MQTT client."""
        self._running = False
        self._client.disconnect()
        self._client.loop_stop()
