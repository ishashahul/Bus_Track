"""
Report task — generates daily analytics reports.
Aggregates trip data, delays, on-time performance.
"""
import logging
import os
from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine, text

from workers.celery_app import celery_app

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://pytransit:changeme@localhost:5432/pytransit"
).replace("postgresql+asyncpg://", "postgresql://")


@celery_app.task(name="workers.tasks.report_task.generate_daily_report")
def generate_daily_report():
    """
    Generate daily analytics report:
    - Total trips completed
    - Average delay per route
    - On-time performance percentage
    - Busiest routes
    """
    engine = create_engine(DATABASE_URL)
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    start_of_day = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = yesterday.replace(hour=23, minute=59, second=59, microsecond=999999)

    with engine.connect() as conn:
        # Total trips
        result = conn.execute(
            text(
                "SELECT COUNT(*) FROM trips "
                "WHERE started_at BETWEEN :start AND :end AND status = 'completed'"
            ),
            {"start": start_of_day, "end": end_of_day},
        )
        total_trips = result.scalar() or 0

        # Average delay by route
        result = conn.execute(
            text(
                "SELECT r.name, AVG(tsl.delay_seconds) as avg_delay, COUNT(*) as stop_count "
                "FROM trip_stop_logs tsl "
                "JOIN trips t ON tsl.trip_id = t.id "
                "JOIN routes r ON t.route_id = r.id "
                "WHERE t.started_at BETWEEN :start AND :end "
                "GROUP BY r.name ORDER BY avg_delay DESC"
            ),
            {"start": start_of_day, "end": end_of_day},
        )
        route_delays = [
            {"route": row[0], "avg_delay_seconds": round(row[1] or 0, 1), "stops_served": row[2]}
            for row in result.fetchall()
        ]

        # On-time percentage (delay < 120 seconds)
        result = conn.execute(
            text(
                "SELECT "
                "  COUNT(CASE WHEN delay_seconds < 120 THEN 1 END) as on_time, "
                "  COUNT(*) as total "
                "FROM trip_stop_logs tsl "
                "JOIN trips t ON tsl.trip_id = t.id "
                "WHERE t.started_at BETWEEN :start AND :end"
            ),
            {"start": start_of_day, "end": end_of_day},
        )
        row = result.fetchone()
        on_time_pct = (row[0] / row[1] * 100) if row and row[1] > 0 else 0

    report = {
        "date": yesterday.strftime("%Y-%m-%d"),
        "total_trips": total_trips,
        "on_time_percentage": round(on_time_pct, 1),
        "route_delays": route_delays,
    }

    logger.info(f"📊 Daily report for {report['date']}: {total_trips} trips, {on_time_pct:.1f}% on-time")
    return report
