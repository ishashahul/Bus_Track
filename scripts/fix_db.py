import sqlite3
import os

db_path = "database/pytransit_dev.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print(f"Ensuring tables exist in {db_path}...")

# Create driver_assignments
cursor.execute("""
CREATE TABLE IF NOT EXISTS driver_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    driver_id INTEGER NOT NULL,
    bus_id INTEGER NOT NULL,
    route_id INTEGER NOT NULL,
    is_active BOOLEAN DEFAULT 1,
    assigned_at DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

# Create incident_reports
cursor.execute("""
CREATE TABLE IF NOT EXISTS incident_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trip_id INTEGER,
    driver_id INTEGER,
    bus_id INTEGER,
    incident_type VARCHAR(30) NOT NULL,
    severity VARCHAR(20) DEFAULT 'high',
    status VARCHAR(20) DEFAULT 'open',
    title VARCHAR(255) NOT NULL,
    description TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    resolved_at DATETIME
)
""")

# Create notifications
cursor.execute("""
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type VARCHAR(50) NOT NULL,
    priority VARCHAR(20) DEFAULT 'normal',
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    route_id INTEGER,
    bus_id INTEGER,
    incident_id INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

# Add sample data if empty
cursor.execute("SELECT COUNT(*) FROM driver_assignments")
if cursor.fetchone()[0] == 0:
    print("Adding sample data...")
    # Sample Driver (id=1 likely exists if you created admin or others)
    # We'll just insert some dummy IDs for the demo
    cursor.execute("INSERT INTO driver_assignments (driver_id, bus_id, route_id) VALUES (1, 1, 1)")
    
    cursor.execute("""
    INSERT INTO incident_reports (incident_type, severity, status, title, description, bus_id) 
    VALUES ('breakdown', 'high', 'open', 'Bus 101 Engine Overheat', 'Vehicle stopped near North Campus stop. Maintenance dispatched.', 1)
    """)
    
    cursor.execute("""
    INSERT INTO notifications (type, priority, title, message) 
    VALUES ('delay', 'high', 'Route 42 Delay', 'Significant traffic on Route 42. Expect 15-minute delays.')
    """)

conn.commit()
conn.close()
print("Database tables verified and sample data added.")
