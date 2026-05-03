# PyTransit — Setup Guide

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.13+ | [python.org](https://python.org) |
| Docker Desktop | Latest | [docker.com](https://docker.com) |
| Git | Latest | [git-scm.com](https://git-scm.com) |
| Flutter SDK | 3.x | [flutter.dev](https://flutter.dev) (optional) |

---

## Quick Start (Docker — Recommended)

### 1. Clone and configure

```bash
git clone https://github.com/yourorg/pytransit.git
cd pytransit
cp .env.example .env
# Edit .env with your values (change passwords!)
```

### 2. Start all services

```bash
docker-compose -f infra/docker/docker-compose.yml up -d
```

This starts: PostgreSQL, Redis, Mosquitto, Gateway, Location Service, Celery Worker, Django Admin, Nginx.

### 3. Run database migrations

```bash
# From project root
pip install alembic psycopg2-binary python-dotenv
alembic -c database/migrations/alembic.ini upgrade head
```

### 4. Seed sample data

```bash
pip install sqlalchemy psycopg2-binary passlib[bcrypt] python-dotenv
python database/seeds/seed_routes.py
```

### 5. Verify services

| Service | URL |
|---------|-----|
| API Gateway | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| Django Admin | http://localhost:8080 |
| Nginx (unified) | http://localhost:80 |

---

## Manual Setup (Without Docker)

### Step 1 — Infrastructure dependencies

Install PostgreSQL, Redis, and Mosquitto locally, then update `.env`:
```
DATABASE_URL=postgresql+asyncpg://pytransit:yourpassword@localhost:5432/pytransit
REDIS_URL=redis://localhost:6379/0
MQTT_BROKER_HOST=localhost
```

Create the database:
```sql
CREATE USER pytransit WITH PASSWORD 'yourpassword';
CREATE DATABASE pytransit OWNER pytransit;
```

### Step 2 — Gateway

```bash
cd backend/gateway
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Step 3 — Location Service

```bash
cd backend/location_service
pip install -r requirements.txt
python main.py
```

### Step 4 — Route Service

```bash
cd backend/route_service
pip install -r requirements.txt
uvicorn main:app --reload --port 8002
```

### Step 5 — Celery Worker

```bash
cd workers
pip install -r requirements.txt
celery -A celery_app worker --loglevel=info --beat
```

### Step 6 — Train ML Model

```bash
cd ml
pip install -r requirements.txt
python train.py
```

### Step 7 — Django Admin Dashboard

```bash
cd apps/admin_dashboard
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8080
```

---

## Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx websockets

# Unit tests (no external services required)
pytest tests/unit/ -v

# Integration tests (requires all services running)
pytest tests/integration/ -v -m integration
```

---

## Flutter Apps

### Driver App

```bash
cd apps/driver_app
flutter pub get
flutter run
```

> **Note**: Update `_brokerHost` in `mqtt_service.dart` and `_baseUrl` in `auth_service.dart` to point to your gateway.

### Passenger App

```bash
cd apps/passenger_app
flutter pub get
flutter run
```

---

## Default Credentials (from seed data)

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@pytransit.io | admin123 |
| Driver 1 | driver1@pytransit.io | driver123 |
| Driver 2 | driver2@pytransit.io | driver123 |
| Passenger | passenger@pytransit.io | pass123 |

> ⚠️ **Change all passwords before production deployment!**

---

## Environment Variables Reference

See [`.env.example`](../.env.example) for the full list with descriptions.

Key variables:

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL async URL |
| `REDIS_URL` | Redis connection URL |
| `JWT_SECRET_KEY` | JWT signing key (min 32 chars) |
| `MQTT_BROKER_HOST` | Mosquitto hostname |
| `DJANGO_SECRET_KEY` | Django secret key |

---

## Production Checklist

- [ ] Change all default passwords in `.env`
- [ ] Set `DJANGO_DEBUG=False`
- [ ] Enable MQTT authentication (`password_file` in `mosquitto.conf`)
- [ ] Use a strong `JWT_SECRET_KEY`
- [ ] Configure proper `ALLOWED_HOSTS` and `ALLOWED_ORIGINS`
- [ ] Set up SSL/TLS on Nginx (certbot/Let's Encrypt)
- [ ] Configure PostgreSQL backups
- [ ] Set `DEBUG=false` in gateway
- [ ] Train ML model on real production data
