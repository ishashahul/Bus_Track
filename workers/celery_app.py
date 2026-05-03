"""
Celery application — broker config, task autodiscovery, and beat schedule.
"""
import os

from celery import Celery
from celery.schedules import crontab
from dotenv import load_dotenv

load_dotenv()

celery_app = Celery(
    "pytransit_workers",
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/2"),
)

celery_app.conf.update(
    # Serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,

    # Task settings
    task_track_started=True,
    task_time_limit=300,  # 5 minute hard limit
    task_soft_time_limit=240,  # 4 minute soft limit
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,

    # Result backend
    result_expires=3600,  # Results expire after 1 hour
)

# Auto-discover tasks
celery_app.autodiscover_tasks(["workers.tasks"])

# ── Beat schedule (periodic tasks) ──
celery_app.conf.beat_schedule = {
    "recalculate-etas-every-30s": {
        "task": "workers.tasks.eta_task.recalculate_all_etas",
        "schedule": 30.0,  # Every 30 seconds
    },
    "cleanup-stale-positions-every-5min": {
        "task": "workers.tasks.cleanup_task.cleanup_stale_records",
        "schedule": 300.0,  # Every 5 minutes
    },
    "daily-analytics-report": {
        "task": "workers.tasks.report_task.generate_daily_report",
        "schedule": crontab(hour=2, minute=0),  # 2:00 AM UTC daily
    },
}
