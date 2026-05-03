"""
Cleanup task — removes stale GPS records and expired data.
"""
import logging
import os

import redis

from workers.celery_app import celery_app

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
STALE_THRESHOLD_SECONDS = 600  # 10 minutes


@celery_app.task(name="workers.tasks.cleanup_task.cleanup_stale_records")
def cleanup_stale_records():
    """
    Remove bus positions that haven't been updated in STALE_THRESHOLD_SECONDS.
    Redis TTL handles most expiry, but this catches edge cases.
    """
    r = redis.from_url(REDIS_URL, decode_responses=True)

    removed = 0
    for key in r.scan_iter("bus:*:position"):
        ttl = r.ttl(key)
        if ttl == -1:  # No expiry set (shouldn't happen, but safety)
            r.expire(key, STALE_THRESHOLD_SECONDS)
        elif ttl == -2:  # Key doesn't exist
            continue

    # Also clean up orphaned ETA entries
    for key in r.scan_iter("bus:*:eta"):
        bus_id = key.split(":")[1]
        if not r.exists(f"bus:{bus_id}:position"):
            r.delete(key)
            removed += 1

    logger.info(f"🧹 Cleanup complete — removed {removed} orphaned records")
    return {"removed": removed}
