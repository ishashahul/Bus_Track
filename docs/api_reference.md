# PyTransit — API Reference

Base URL: `http://localhost:8000/api/v1`

## Authentication

### POST `/auth/register`
Register a new user.

**Body**
```json
{
  "email": "user@example.com",
  "password": "securepassword",
  "full_name": "John Doe",
  "role": "passenger"
}
```
**Response** `201`
```json
{ "id": 1, "email": "...", "full_name": "...", "role": "passenger", "is_active": true, "created_at": "..." }
```

---

### POST `/auth/login`
Authenticate and receive JWT tokens.

**Body**
```json
{ "email": "user@example.com", "password": "securepassword" }
```
**Response** `200`
```json
{ "access_token": "eyJ...", "refresh_token": "eyJ...", "token_type": "bearer" }
```

---

### POST `/auth/refresh`
Exchange a refresh token for a new access token.

**Body**
```json
{ "refresh_token": "eyJ..." }
```
**Response** `200` — same as login response.

---

## Bus Tracking

> All endpoints require `Authorization: Bearer <token>` header.

### GET `/bus/positions`
Get live positions of all active buses.

**Response** `200`
```json
{
  "buses": [
    {
      "bus_id": "BT-001",
      "bus_number": "BT-001",
      "is_active": true,
      "current_position": {
        "bus_id": "BT-001",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "speed": 35.5,
        "heading": 90.0,
        "timestamp": "2026-04-21T10:00:00Z",
        "route_id": 1
      }
    }
  ],
  "total": 1
}
```

---

### GET `/bus/{bus_id}/position`
Get live position of a specific bus.

**Response** `200` — single `BusPosition` object.
**Response** `404` — no live data for this bus.

---

### GET `/bus/{bus_id}/eta`
Get predicted ETAs for a bus at upcoming stops (from Redis cache).

**Response** `200`
```json
{
  "bus_id": "BT-001",
  "route_id": 1,
  "etas": [
    {
      "bus_id": "BT-001",
      "stop_id": 2,
      "stop_name": "MG Road",
      "eta_minutes": 8.5,
      "eta_arrival": "2026-04-21T10:08:30Z",
      "confidence": 0.87,
      "distance_km": 1.4
    }
  ]
}
```

---

## Routes & Stops

### GET `/routes/`
List all active routes.

**Query params**: `active_only=true` (default)

**Response** `200`
```json
{
  "routes": [
    { "id": 1, "name": "Airport Express", "route_code": "AE-01", "color": "#EF4444", "is_active": true }
  ],
  "total": 3
}
```

---

### GET `/routes/{route_id}`
Get a single route.

---

### GET `/routes/{route_id}/stops`
Get all stops for a route, ordered by sequence.

**Response** `200`
```json
{
  "route_id": 1,
  "route_name": "Airport Express",
  "stops": [
    { "id": 1, "name": "Central Station", "latitude": 12.9716, "longitude": 77.5946, "sequence_order": 1, "avg_dwell_seconds": 45 }
  ],
  "total": 5
}
```

---

## Admin Endpoints

> Require admin JWT token.

### POST `/admin/routes`
Create a new route.

### PUT `/admin/routes/{id}`
Update route details.

### DELETE `/admin/routes/{id}`
Delete a route (cascades to stops).

### POST `/admin/stops`
Add a stop to a route.

### DELETE `/admin/stops/{id}`
Remove a stop.

### GET `/admin/users`
List all users.

### PUT `/admin/users/{id}/deactivate`
Deactivate a user account.

---

## WebSocket

### `GET /ws/bus/{room}`
Connect to live bus position updates for a room.

- **room** = route ID, `global`, or any custom string
- Messages received: `{"type": "position_update", "bus_id": "...", "latitude": ..., ...}`
- Send `"ping"` to receive `{"type": "pong"}`

### `GET /ws/notifications`
Connect to live notifications (arrival alerts, delays).

- Messages received: `{"type": "arrival_alert"|"delay_alert", "message": "...", ...}`

---

## Health

### GET `/health`
Returns gateway health status.

```json
{ "status": "healthy", "service": "PyTransit Gateway", "version": "1.0.0", "ws_connections": 5 }
```

---

## Error Responses

| Code | Meaning |
|------|---------|
| 400 | Bad request / validation error |
| 401 | Missing or invalid JWT |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 409 | Conflict (e.g. email already exists) |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
