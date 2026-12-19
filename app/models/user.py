"""Local-only user preference model."""

from __future__ import annotations

from typing import Any

from app.extensions import db
from app.models.base import isoformat, utcnow
from weather_app.preferences import UserPreferences


class UserPreference(db.Model):
    __tablename__ = "user_preferences"

    id = db.Column(db.Integer, primary_key=True, default=1)
    age_group = db.Column(db.String(20), nullable=False, default="adult")
    sensitivity = db.Column(db.String(20), nullable=False, default="normal")
    activity = db.Column(db.String(20), nullable=False, default="medium")
    outdoor_duration = db.Column(db.String(20), nullable=False, default="short")
    transport = db.Column(db.String(20), nullable=False, default="transit")
    rain_sensitive = db.Column(db.Boolean, nullable=False, default=False)
    sun_sensitive = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )

    __table_args__ = (db.CheckConstraint("id = 1", name="single_local_profile"),)

    def to_domain(self) -> UserPreferences:
        return UserPreferences(
            age_group=self.age_group,
            sensitivity=self.sensitivity,
            activity=self.activity,
            outdoor_duration=self.outdoor_duration,
            transport=self.transport,
            rain_sensitive=self.rain_sensitive,
            sun_sensitive=self.sun_sensitive,
        )

    def update_from_domain(self, preferences: UserPreferences) -> None:
        self.age_group = preferences.age_group
        self.sensitivity = preferences.sensitivity
        self.activity = preferences.activity
        self.outdoor_duration = preferences.outdoor_duration
        self.transport = preferences.transport
        self.rain_sensitive = preferences.rain_sensitive
        self.sun_sensitive = preferences.sun_sensitive
        self.updated_at = utcnow()

    def to_dict(self) -> dict[str, Any]:
        return {
            **self.to_domain().to_dict(),
            "updated_at": isoformat(self.updated_at),
        }

