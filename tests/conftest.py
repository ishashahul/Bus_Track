"""
Pytest configuration and shared fixtures for PyTransit tests.
"""
import os
import sys
import pytest

# Ensure project root is in Python path for all tests
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Set test environment variables before any imports
os.environ.setdefault("JWT_SECRET_KEY", "test_secret_key_for_unit_tests_only_do_not_use_in_prod")
os.environ.setdefault("JWT_ALGORITHM", "HS256")
os.environ.setdefault("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
os.environ.setdefault("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://pytransit:test@localhost:5432/pytransit_test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("CELERY_BROKER_URL", "redis://localhost:6379/14")


def pytest_configure(config):
    """Register custom pytest markers."""
    config.addinivalue_line(
        "markers", "integration: mark test as requiring live services (Redis, DB, MQTT)"
    )


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"
