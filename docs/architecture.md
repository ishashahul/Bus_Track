# PyTransit — Architecture Documentation

## Overview

PyTransit is a real-time GPS-driven public transport intelligence platform. All backend logic runs in Python — no Node.js, no Firebase.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                             │
│   Driver App (Flutter)    Passenger App (Flutter)   Admin (Django)│
│   • GPS → MQTT publish    • WebSocket updates       • Leaflet map │
│   • JWT auth              • Route browsing          • Chart.js    │
└──────────┬────────────────────────┬───────────────────┬──────────┘
           │ MQTT                   │ WebSocket          │ HTTP
           ▼                        ▼                    ▼
┌──────────────────────────────────────────────────────────────────┐
│                       GATEWAY LAYER                              │
│                    FastAPI Gateway :8000                         │
│         JWT auth · routing · WebSocket hub · rate limiting       │
└──────┬──────────────────────┬──────────────────────┬────────────┘
       │                      │                      │
       ▼                      ▼                      ▼
┌─────────────┐  ┌────────────────────┐  ┌──────────────────────┐
│  Location   │  │   Route Service    │  │   Celery ETA Worker  │
│  Service    │  │   :8002            │  │   + Beat Scheduler   │
│  :8001      │  │                    │  │                      │
│ MQTT consum │  │ PostgreSQL ORM     │  │ XGBoost prediction   │
│ Redis write │  │ Route/Stop CRUD    │  │ every 30 seconds     │
│ WS broadcast│  │                    │  │                      │
└──────┬──────┘  └──────────┬─────────┘  └──────┬───────────────┘
       │                    │                    │
       ▼                    ▼                    ▼
┌─────────────┐  ┌──────────────────┐  ┌──────────────────────┐
│   Redis     │  │   PostgreSQL     │  │   Mosquitto MQTT     │
│ :6379       │  │   :5432          │  │   :1883 / :9001      │
│             │  │                  │  │                      │
│ Live GPS    │  │ Users, Routes    │  │ GPS pub/sub broker   │
│ ETA cache   │  │ Stops, Trips     │  │                      │
│ WS pub/sub  │  │ TripStopLogs     │  │                      │
└─────────────┘  └──────────────────┘  └──────────────────────┘
```

## Data Flow

### GPS Ingest Pipeline (Driver → Passenger)

```
Driver App
    │  MQTT publish pytransit/gps/{bus_id}
    ▼
Mosquitto Broker
    │  subscribe
    ▼
Location Service (consumer.py)
    │  write hset bus:{id}:position  │  publish pytransit:bus_positions
    ▼                                ▼
Redis Store                    Gateway WebSocket
                                    │  relay to rooms
                                    ▼
                             Passenger App (flutter_map)
```

### ETA Prediction Pipeline

```
Celery Beat (every 30s)
    │  trigger eta_task
    ▼
eta_task.py
    │  scan bus:*:position from Redis
    ▼
ml/predict.py (XGBoost model)
    │  features: distance, speed, time, traffic, history
    ▼
Redis  bus:{id}:eta  (TTL 120s)
    │
    ▼
Gateway /bus/{id}/eta endpoint
```

## Services

| Service | Port | Purpose |
|---------|------|---------|
| FastAPI Gateway | 8000 | API + WebSocket hub |
| Location Service | internal | MQTT consumer + broadcaster |
| Route Service | 8002 | Route/stop management |
| Notification Service | internal | Arrival/delay alerts |
| Celery Worker | — | ETA + cleanup + reports |
| Django Admin | 8080 | Admin dashboard |
| PostgreSQL | 5432 | Persistent storage |
| Redis | 6379 | Cache + pub/sub |
| Mosquitto | 1883 | MQTT broker |
| Nginx | 80 | Reverse proxy |

## Database Schema

```
users
  id, email, hashed_password, role (driver|passenger|admin), full_name, is_active

routes
  id, name, description, route_code, color, is_active

stops
  id, name, latitude, longitude, route_id→routes, sequence_order, avg_dwell_seconds

buses
  id, bus_number, license_plate, capacity, is_active

trips
  id, route_id→routes, bus_id→buses, driver_id→users, status, scheduled_start, started_at, ended_at

trip_stop_logs
  id, trip_id→trips, stop_id→stops, arrived_at, departed_at, scheduled_arrival, delay_seconds
```

## Redis Key Schema

| Key Pattern | Type | Content | TTL |
|-------------|------|---------|-----|
| `bus:{id}:position` | Hash | lat, lng, speed, heading, timestamp, route_id | 5 min |
| `bus:{id}:eta` | String | JSON ETA list | 2 min |
| `route:{id}:stops` | String | JSON stop list | 10 min |
| `pytransit:bus_positions` | Pub/Sub channel | Position update events | — |
| `pytransit:notifications` | Pub/Sub channel | Alert events | — |
| `pytransit:notification_history` | List | Last 1000 notifications | — |

## Security

- **Auth**: JWT (HS256) with access + refresh token pair
- **Passwords**: bcrypt via passlib
- **Rate limiting**: slowapi (100 req/min per IP default)
- **Admin routes**: role-checked via `require_admin` dependency
- **MQTT**: anonymous in dev; password file in production
- **CORS**: explicit origin allowlist via `ALLOWED_ORIGINS` env var
