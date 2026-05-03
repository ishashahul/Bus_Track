"""
PyTransit Gateway — Settings via pydantic-settings.
All config is loaded from environment variables / .env file.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # ── App ──
    app_name: str = "PyTransit Gateway"
    debug: bool = True

    # ── PostgreSQL ──
    database_url: str = "postgresql+asyncpg://pytransit:changeme@localhost:5432/pytransit"

    # ── Redis ──
    redis_url: str = "redis://localhost:6379/0"

    # ── MQTT ──
    mqtt_broker_host: str = "localhost"
    mqtt_broker_port: int = 1883

    # ── JWT ──
    jwt_secret_key: str = "changeme_super_secret_key_at_least_32_chars"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7

    # ── CORS ──
    allowed_origins: str = "http://localhost:3000,http://localhost:8080,http://127.0.0.1:8080"

    # ── Internal services ──
    location_service_url: str = "http://localhost:8001"
    route_service_url: str = "http://localhost:8002"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore",
    }


@lru_cache
def get_settings() -> Settings:
    return Settings()
