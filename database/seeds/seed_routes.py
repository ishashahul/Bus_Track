"""
Seed script — populates the database with sample routes, stops, buses, and users.
Run: python database/seeds/seed_routes.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from passlib.context import CryptContext

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://pytransit:changeme@localhost:5432/pytransit"
).replace("postgresql+asyncpg://", "postgresql://").replace("sqlite+aiosqlite://", "sqlite://")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

engine = create_engine(DATABASE_URL)

# ── Sample data ──────────────────────────────────────

USERS = [
    {
        "email": "admin@pytransit.io",
        "hashed_password": pwd_context.hash("admin123"),
        "role": "admin",
        "full_name": "System Admin",
    },
    {
        "email": "driver1@pytransit.io",
        "hashed_password": pwd_context.hash("driver123"),
        "role": "driver",
        "full_name": "Rajesh Kumar",
    },
    {
        "email": "driver2@pytransit.io",
        "hashed_password": pwd_context.hash("driver123"),
        "role": "driver",
        "full_name": "Priya Sharma",
    },
    {
        "email": "passenger@pytransit.io",
        "hashed_password": pwd_context.hash("pass123"),
        "role": "passenger",
        "full_name": "Amit Patel",
    },
]

ROUTES = [
    {
        "name": "Airport Express",
        "description": "Direct service from Central Station to International Airport",
        "route_code": "AE-01",
        "color": "#EF4444",
    },
    {
        "name": "City Circular",
        "description": "Loop route covering major city landmarks and commercial areas",
        "route_code": "CC-02",
        "color": "#3B82F6",
    },
    {
        "name": "University Line",
        "description": "Connects main campus, tech park, and residential hubs",
        "route_code": "UL-03",
        "color": "#10B981",
    },
]

# Stops: (name, lat, lng, route_code, sequence)
STOPS = [
    # Airport Express
    ("Central Station", 12.9716, 77.5946, "AE-01", 1),
    ("MG Road", 12.9756, 77.6068, "AE-01", 2),
    ("Indiranagar", 12.9784, 77.6408, "AE-01", 3),
    ("Marathahalli", 12.9591, 77.6974, "AE-01", 4),
    ("Airport Terminal 1", 13.1986, 77.7066, "AE-01", 5),
    # City Circular
    ("Majestic", 12.9767, 77.5713, "CC-02", 1),
    ("Cubbon Park", 12.9763, 77.5929, "CC-02", 2),
    ("Commercial Street", 12.9833, 77.6073, "CC-02", 3),
    ("Koramangala", 12.9352, 77.6245, "CC-02", 4),
    ("JP Nagar", 12.9063, 77.5857, "CC-02", 5),
    ("Basavanagudi", 12.9426, 77.5712, "CC-02", 6),
    # University Line
    ("Tech Park Gate", 12.9279, 77.6271, "UL-03", 1),
    ("Silk Board", 12.9173, 77.6229, "UL-03", 2),
    ("HSR Layout", 12.9116, 77.6389, "UL-03", 3),
    ("Bellandur", 12.9256, 77.6768, "UL-03", 4),
    ("Whitefield Campus", 12.9698, 77.7500, "UL-03", 5),
]

BUSES = [
    {"bus_number": "BT-001", "license_plate": "KA-01-AB-1234", "capacity": 50},
    {"bus_number": "BT-002", "license_plate": "KA-01-CD-5678", "capacity": 45},
    {"bus_number": "BT-003", "license_plate": "KA-01-EF-9012", "capacity": 55},
    {"bus_number": "BT-004", "license_plate": "KA-01-GH-3456", "capacity": 40},
    {"bus_number": "BT-005", "license_plate": "KA-01-IJ-7890", "capacity": 50},
]


def seed():
    with engine.connect() as conn:
        # Insert users
        for user in USERS:
            conn.execute(
                text(
                    "INSERT INTO users (email, hashed_password, role, full_name) "
                    "VALUES (:email, :hashed_password, :role, :full_name) "
                    "ON CONFLICT DO NOTHING"
                ),
                user,
            )

        # Insert routes
        for route in ROUTES:
            conn.execute(
                text(
                    "INSERT INTO routes (name, description, route_code, color) "
                    "VALUES (:name, :description, :route_code, :color) "
                    "ON CONFLICT DO NOTHING"
                ),
                route,
            )

        # Insert stops (resolve route_id from route_code)
        for name, lat, lng, route_code, seq in STOPS:
            result = conn.execute(
                text("SELECT id FROM routes WHERE route_code = :code"),
                {"code": route_code},
            )
            row = result.fetchone()
            if row:
                conn.execute(
                    text(
                        "INSERT INTO stops (name, latitude, longitude, route_id, sequence_order) "
                        "VALUES (:name, :lat, :lng, :route_id, :seq) "
                        "ON CONFLICT DO NOTHING"
                    ),
                    {"name": name, "lat": lat, "lng": lng, "route_id": row[0], "seq": seq},
                )

        # Insert buses
        for bus in BUSES:
            conn.execute(
                text(
                    "INSERT INTO buses (bus_number, license_plate, capacity) "
                    "VALUES (:bus_number, :license_plate, :capacity) "
                    "ON CONFLICT DO NOTHING"
                ),
                bus,
            )

        conn.commit()
        print("✅ Seed data inserted successfully!")


if __name__ == "__main__":
    seed()
