"""Fleet views — live map and bus list for admin dashboard."""
import json
import redis
from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login

from apps.fleet.models import Bus, DriverAssignment, IncidentReport, Notification, Route, Stop


def signup(request):
    """Handle user registration."""
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("fleet:live_map")
    else:
        form = UserCreationForm()
    return render(request, "registration/signup.html", {"form": form})


@login_required
def live_map(request):
    """Render the live map page with bus positions from Redis."""
    buses = []
    try:
        r = redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=0.5)
        for key in r.scan_iter("bus:*:position"):
            data = r.hgetall(key)
            if data:
                bus_id = key.split(":")[1]
                buses.append({
                    "bus_id": bus_id,
                    "bus_number": data.get("bus_number", bus_id),
                    "latitude": float(data.get("latitude", 0)),
                    "longitude": float(data.get("longitude", 0)),
                    "speed": float(data["speed"]) if data.get("speed") else 0,
                    "heading": float(data["heading"]) if data.get("heading") else 0,
                    "route_id": data.get("route_id", ""),
                    "timestamp": data.get("timestamp", ""),
                })
    except Exception:
        # Silently fail if Redis is down (common in local dev)
        pass

    # Fallback to SQLite if no buses found in Redis
    if not buses:
        import sqlite3
        try:
            conn = sqlite3.connect(settings.DATABASES['default']['NAME'])
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM live_positions")
            rows = cursor.fetchall()
            for row in rows:
                buses.append({
                    "bus_id": row['bus_id'],
                    "bus_number": row['bus_number'] or row['bus_id'],
                    "latitude": row['latitude'],
                    "longitude": row['longitude'],
                    "speed": row['speed'] or 0,
                    "heading": row['heading'] or 0,
                    "route_id": row['route_id'],
                    "timestamp": row['timestamp'],
                })
            conn.close()
        except Exception as e:
            print(f"SQLite fallback failed: {e}")

    # Get routes with stops for map overlay
    routes = Route.objects.filter(is_active=True).prefetch_related("stops")
    route_data = []
    for route in routes:
        stops = list(
            route.stops.order_by("sequence_order").values(
                "id", "name", "latitude", "longitude", "sequence_order"
            )
        )
        route_data.append({
            "id": route.id,
            "name": route.name,
            "route_code": route.route_code,
            "color": route.color,
            "stops": stops,
        })

    context = {
        "buses_json": json.dumps(buses),
        "routes_json": json.dumps(route_data),
        "bus_count": len(buses),
        "route_count": routes.count(),
        "ws_url": settings.GATEWAY_WS_URL,
    }
    return render(request, "fleet/map.html", context)


@login_required
def bus_list(request):
    """Render bus fleet listing page."""
    buses = Bus.objects.all().order_by("bus_number")
    routes = Route.objects.filter(is_active=True)

    context = {
        "buses": buses,
        "routes": routes,
    }
    return render(request, "fleet/bus_list.html", context)


@login_required
def assignment_list(request):
    """Render driver assignments page."""
    assignments = DriverAssignment.objects.all().order_by("-assigned_at")
    return render(request, "fleet/assignment_list.html", {"assignments": assignments})


@login_required
def incident_list(request):
    """Render incident reports page."""
    incidents = IncidentReport.objects.all().order_by("-created_at")
    return render(request, "fleet/incident_list.html", {"incidents": incidents})


@login_required
def notification_list(request):
    """Render system notifications page."""
    notifications = Notification.objects.all().order_by("-created_at")
    return render(request, "fleet/notification_list.html", {"notifications": notifications})


def live_positions_json(request):
    """JSON API returning live bus positions from Redis or SQLite."""
    from django.http import JsonResponse
    buses = []
    # 1. Try Redis
    try:
        r = redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=0.1)
        for key in r.scan_iter("bus:*:position"):
            data = r.hgetall(key)
            if data:
                buses.append(data)
    except Exception:
        pass

    # 2. Try SQLite if Redis empty
    if not buses:
        import sqlite3
        try:
            conn = sqlite3.connect(settings.DATABASES['default']['NAME'])
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM live_positions")
            rows = cursor.fetchall()
            buses = [dict(r) for r in rows]
            conn.close()
        except Exception:
            pass

    return JsonResponse({"buses": buses})


def assignments_list(request):
    """Show current and recent driver assignments."""
    assignments = (
        DriverAssignment.objects.select_related("driver", "bus", "route")
        .order_by("-assigned_at")[:100]
    )
    return render(
        request,
        "fleet/assignments.html",
        {"assignments": assignments},
    )


def incidents_list(request):
    """Show SOS and breakdown incidents."""
    incidents = (
        IncidentReport.objects.select_related("driver", "bus")
        .order_by("-created_at")[:100]
    )
    return render(
        request,
        "fleet/incidents.html",
        {"incidents": incidents},
    )


def notifications_list(request):
    """Show persisted notification history."""
    notifications = Notification.objects.order_by("-created_at")[:100]
    return render(
        request,
        "fleet/notifications.html",
        {"notifications": notifications},
    )
