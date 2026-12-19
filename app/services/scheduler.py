"""APScheduler cache-refresh integration."""

from __future__ import annotations

import atexit
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask

from app.services.factory import ServiceContainer
from weather_app.cities import CITY_CATALOG


@dataclass
class SchedulerState:
    running: bool = False
    last_started_at: str | None = None
    last_finished_at: str | None = None
    last_results: dict[str, str] = field(default_factory=dict)


def start_scheduler(
    app: Flask, services: ServiceContainer
) -> BackgroundScheduler | None:
    if not app.config["SCHEDULER_ENABLED"] or app.config.get("TESTING"):
        return None

    state = SchedulerState()
    scheduler = BackgroundScheduler(
        daemon=True,
        job_defaults={"coalesce": True, "max_instances": 1, "misfire_grace_time": 120},
    )

    def refresh_all() -> None:
        state.running = True
        state.last_started_at = datetime.now(timezone.utc).isoformat()
        results: dict[str, str] = {}
        with app.app_context():
            for slug in CITY_CATALOG:
                try:
                    bundle = services.weather.get_weather(
                        slug, hours=24, days=15, force_refresh=True
                    )
                    results[slug] = f"ok:{bundle.payload['meta']['mode']}"
                except Exception as exc:
                    results[slug] = f"failed:{type(exc).__name__}"
                    app.logger.warning(
                        "Scheduled refresh failed for %s: %s",
                        slug,
                        type(exc).__name__,
                    )
        state.last_results = results
        state.last_finished_at = datetime.now(timezone.utc).isoformat()
        state.running = False

    scheduler.add_job(
        refresh_all,
        "interval",
        minutes=int(app.config["SCHEDULER_REFRESH_MINUTES"]),
        id="weather-cache-refresh",
        replace_existing=True,
    )
    scheduler.start()
    app.extensions["scheduler"] = scheduler
    app.extensions["scheduler_state"] = state
    app.extensions["scheduled_refresh"] = refresh_all
    atexit.register(lambda: scheduler.shutdown(wait=False) if scheduler.running else None)
    return scheduler

