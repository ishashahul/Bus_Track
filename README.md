# 🚍 PyTransit — Unified Bus Tracking System

> Real-time, GPS-driven public transport intelligence platform — built entirely on Python.

## Architecture

```
┌─────────────┐  ┌──────────────┐  ┌─────────────────┐
│ Driver App  │  │ Passenger App│  │ Admin Dashboard  │
│  (Flutter)  │  │  (Flutter)   │  │    (Django)      │
└──────┬──────┘  └──────┬───────┘  └────────┬────────┘
       │ MQTT           │ WebSocket         │ HTTP
       ▼                ▼                   ▼
┌──────────────────────────────────────────────────────┐
│              FastAPI Gateway                         │
│         JWT auth · routing · WebSocket hub            │
└──────┬──────────────┬──────────────────┬─────────────┘
       │              │                  │
       ▼              ▼                  ▼
┌────────────┐ ┌─────────────┐ ┌──────────────────┐
│ Location   │ │ Route       │ │ Celery ETA Worker│
│ Service    │ │ Service     │ │ scikit-learn      │
│ MQTT→Redis │ │ Stops/Sched │ │ async tasks       │
└──────┬─────┘ └──────┬──────┘ └────────┬─────────┘
       │              │                 │
       ▼              ▼                 ▼
┌────────────┐ ┌─────────────┐ ┌──────────────────┐
│   Redis    │ │ PostgreSQL  │ │   Mosquitto      │
│ Live GPS   │ │ SQLAlchemy  │ │   MQTT broker    │
│ ETA cache  │ │   ORM       │ │                  │
└────────────┘ └─────────────┘ └──────────────────┘
```

## Tech Stack

| Component | Technology |
|-----------|-----------|
| API Gateway | FastAPI + uvicorn |
| WebSocket | FastAPI WebSocket + websockets |
| ORM | SQLAlchemy + Alembic |
| Cache | redis-py |
| MQTT | paho-mqtt |
| Background Tasks | Celery + Redis broker |
| ML / ETA | XGBoost, scikit-learn, pandas |
| Auth | python-jose, passlib, bcrypt |
| Validation | pydantic / pydantic-settings |
| Admin Dashboard | Django + Leaflet.js |
| Maps | OpenStreetMap / Leaflet |
| Push Notifications | WebSocket-based (no Firebase) |
| Testing | pytest + httpx |
| Containerisation | Docker + Docker Compose |

## Quick Start

```bash
# 1. Clone and configure
cp .env.example .env
# Edit .env with your values

# 2. Start infrastructure
docker-compose -f infra/docker/docker-compose.yml up -d

# 3. Run migrations
alembic -c database/migrations/alembic.ini upgrade head

# 4. Seed sample data
python database/seeds/seed_routes.py

# 5. Start gateway
cd backend/gateway && uvicorn main:app --reload

# 6. Start location service
cd backend/location_service && python main.py

# 7. Start Celery worker
cd workers && celery -A celery_app worker -l info

# 8. Start Django admin
cd apps/admin_dashboard && python manage.py runserver 0.0.0.0:8080
```

## Project Structure

```
pytransit/
├── apps/                    # Client applications
│   ├── admin_dashboard/     # Django web admin
│   ├── driver_app/          # Flutter driver app
│   └── passenger_app/       # Flutter passenger app
├── backend/                 # Python microservices
│   ├── gateway/             # FastAPI API gateway
│   ├── location_service/    # GPS ingest + broadcast
│   ├── route_service/       # Route & stop management
│   └── notification_service/# Push alert dispatcher
├── workers/                 # Celery task workers
├── ml/                      # ML ETA prediction model
├── database/                # Alembic migrations + seeds
├── infra/                   # Docker, Nginx, Mosquitto
├── tests/                   # Unit + integration tests
└── docs/                    # Documentation
```

## License

MIT
