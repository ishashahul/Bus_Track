import os
import sys
import json
import time
import random
import logging
import sqlite3
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger("gps_simulator")

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "pytransit_dev.db")

# MQTT Config
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_TOPIC_PREFIX = "pytransit/gps"

def get_routes_and_stops():
    """Fetch routes and their stops from the local SQLite database."""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Get active routes
        cursor.execute("SELECT id, route_code, name FROM routes WHERE is_active = 1")
        routes = cursor.fetchall()
        
        route_data = []
        for route in routes:
            cursor.execute("""
                SELECT latitude, longitude, sequence_order 
                FROM stops 
                WHERE route_id = ? 
                ORDER BY sequence_order
            """, (route['id'],))
            stops = cursor.fetchall()
            route_data.append({
                "id": route['id'],
                "code": route['route_code'],
                "stops": [{"lat": s['latitude'], "lng": s['longitude']} for s in stops]
            })
        
        conn.close()
        return route_data
    except Exception as e:
        logger.error(f"Error fetching data from DB: {e}")
        return []

def interpolate(p1, p2, fraction):
    """Interpolate between two GPS points."""
    lat = p1['lat'] + (p2['lat'] - p1['lat']) * fraction
    lng = p1['lng'] + (p2['lng'] - p1['lng']) * fraction
    return {"lat": lat, "lng": lng}

def run_simulator():
    routes = get_routes_and_stops()
    if not routes:
        logger.error("No routes found. Seeding required?")
        return

    # Initialize MQTT client
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_start()
        logger.info(f"Connected to MQTT broker at {MQTT_BROKER}")
    except Exception as e:
        logger.error(f"Failed to connect to MQTT: {e}")
        return

    # Track progress for each bus (one bus per route)
    buses = []
    for r in routes:
        buses.append({
            "bus_id": f"SIM-{r['code']}",
            "route_id": r['id'],
            "stops": r['stops'],
            "current_stop_idx": 0,
            "fraction": 0.0,
            "speed": random.uniform(30.0, 50.0)
        })

    logger.info("Starting simulation loop...")
    try:
        while True:
            for bus in buses:
                stops = bus['stops']
                if len(stops) < 2: continue
                
                idx = bus['current_stop_idx']
                next_idx = (idx + 1) % len(stops)
                
                # Move fraction
                bus['fraction'] += 0.05
                if bus['fraction'] >= 1.0:
                    bus['fraction'] = 0.0
                    bus['current_stop_idx'] = next_idx
                    idx = next_idx
                    next_idx = (idx + 1) % len(stops)
                
                # Calculate current position
                pos = interpolate(stops[idx], stops[next_idx], bus['fraction'])
                
                # Prepare payload
                payload = {
                    "bus_id": bus['bus_id'],
                    "latitude": pos['lat'],
                    "longitude": pos['lng'],
                    "speed": round(bus['speed'] + random.uniform(-5, 5), 2),
                    "heading": random.randint(0, 360),
                    "route_id": bus['route_id'],
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
                
                # Publish
                topic = f"{MQTT_TOPIC_PREFIX}/{bus['bus_id']}"
                logger.info(f"📍 Publishing: {bus['bus_id']} at {pos['lat']}, {pos['lng']}")
                client.publish(topic, json.dumps(payload))
                
            time.sleep(2)  # Update every 2 seconds
    except KeyboardInterrupt:
        logger.info("Simulation stopped.")
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    run_simulator()
