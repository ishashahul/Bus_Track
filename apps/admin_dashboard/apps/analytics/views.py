"""Analytics views — route stats, delay reports, dashboard charts."""
import json
from datetime import datetime, timedelta, timezone

from django.db import connection
from django.shortcuts import render


def dashboard(request):
    """Render analytics dashboard with charts."""
    # Initialize defaults
    trips_today = 0
    status_data = {"completed": 0, "active": 0, "delayed": 0}
    route_stats = []
    daily_trips = []
    on_time_pct = 100.0

    # Try to fetch from database
    try:
        with connection.cursor() as cursor:
            # Total trips today
            today = datetime.now(timezone.utc).date()
            # SQLite uses '?' instead of '%s' and has different date functions
            is_sqlite = connection.vendor == 'sqlite'
            date_func = "date(started_at)" if is_sqlite else "DATE(started_at)"
            param_char = "?" if is_sqlite else "%s"

            cursor.execute(
                f"SELECT COUNT(*) FROM trips WHERE {date_func} = {param_char}", [today]
            )
            trips_today = cursor.fetchone()[0]

            # Trips by status
            cursor.execute(
                "SELECT status, COUNT(*) FROM trips GROUP BY status ORDER BY status"
            )
            status_data = {row[0]: row[1] for row in cursor.fetchall()}

            # Daily trip counts (last 7 days)
            week_ago = today - timedelta(days=7)
            cursor.execute(
                f"SELECT {date_func}, COUNT(*) FROM trips WHERE {date_func} >= {param_char} GROUP BY {date_func} ORDER BY {date_func}",
                [week_ago],
            )
            daily_trips = [
                {"date": row[0] if isinstance(row[0], str) else row[0].isoformat(), "count": row[1]}
                for row in cursor.fetchall()
            ]
    except Exception as e:
        # Gracefully handle missing tables/PostgreSQL failure
        print(f"Analytics query failed: {e}")

    context = {
        "trips_today": trips_today,
        "status_data_json": json.dumps(status_data),
        "route_stats_json": json.dumps(route_stats),
        "daily_trips_json": json.dumps(daily_trips),
        "on_time_pct": on_time_pct,
    }
    return render(request, "analytics/dashboard.html", context)
