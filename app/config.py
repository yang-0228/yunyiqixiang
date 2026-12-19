"""Configuration values for local, test and production-like runs."""

from __future__ import annotations

import os
from pathlib import Path

from weather_app.paths import default_data_dir


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = default_data_dir(PROJECT_ROOT)


class BaseConfig:
    SYSTEM_VERSION = "1.0.0"
    SECRET_KEY = os.getenv("WEATHER_APP_SECRET_KEY", "dev-only-change-before-deployment")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "WEATHER_APP_DATABASE_URI",
        f"sqlite:///{(PROJECT_ROOT / 'instance' / 'weather_wardrobe.db').as_posix()}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    DATA_DIR = str(DATA_ROOT)
    CACHE_DIR = os.getenv(
        "WEATHER_APP_CACHE_DIR", str(DATA_ROOT / "cache" / "weather")
    )
    SNAPSHOT_DIR = os.getenv(
        "WEATHER_APP_SNAPSHOT_DIR", str(DATA_ROOT / "snapshots")
    )
    PREFERENCE_FILE = os.getenv(
        "WEATHER_APP_PREFERENCE_FILE",
        str(DATA_ROOT / "preferences" / "user_preferences.json"),
    )

    WEATHER_OFFLINE_ONLY = os.getenv("WEATHER_OFFLINE_ONLY", "").lower() in {
        "1",
        "true",
        "yes",
    }
    CITY_SEARCH_LOCAL_ONLY = os.getenv("CITY_SEARCH_LOCAL_ONLY", "").lower() in {
        "1",
        "true",
        "yes",
    }
    WEATHER_REQUEST_TIMEOUT_CONNECT = 5.0
    WEATHER_REQUEST_TIMEOUT_READ = 20.0
    WEATHER_MAX_RETRIES = 3
    SCHEDULER_ENABLED = os.getenv("WEATHER_SCHEDULER_ENABLED", "true").lower() in {
        "1",
        "true",
        "yes",
    }
    SCHEDULER_REFRESH_MINUTES = 15
    MAX_CONTENT_LENGTH = 1024 * 1024
    JSON_SORT_KEYS = False


class TestConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WEATHER_OFFLINE_ONLY = True
    CITY_SEARCH_LOCAL_ONLY = True
    SCHEDULER_ENABLED = False
    CACHE_DIR = str(PROJECT_ROOT / "tests" / ".cache")

