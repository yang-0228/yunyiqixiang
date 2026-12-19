"""Weather query audit persistence."""

from __future__ import annotations

from app.extensions import db
from app.models import WeatherQueryLog


class WeatherLogRepository:
    def add(
        self,
        *,
        city_id: int | None,
        mode: str,
        source: str,
        updated_at: str,
        succeeded: bool,
        error_summary: str = "",
    ) -> WeatherQueryLog:
        log = WeatherQueryLog(
            city_id=city_id,
            data_mode=mode,
            source=source,
            updated_at=updated_at,
            succeeded=succeeded,
            error_summary=error_summary[:500],
        )
        db.session.add(log)
        db.session.flush()
        return log

    def list_recent(self, limit: int = 20) -> list[WeatherQueryLog]:
        return (
            WeatherQueryLog.query.order_by(WeatherQueryLog.requested_at.desc())
            .limit(limit)
            .all()
        )

