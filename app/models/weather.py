"""City, favorite and weather-query audit models."""

from __future__ import annotations

from typing import Any

from app.extensions import db
from app.models.base import isoformat, utcnow


class City(db.Model):
    __tablename__ = "cities"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(64), nullable=False, unique=True, index=True)
    name = db.Column(db.String(80), nullable=False, index=True)
    province = db.Column(db.String(80), nullable=False, default="")
    country = db.Column(db.String(80), nullable=False, default="中国")
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    timezone = db.Column(db.String(80), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    favorites = db.relationship(
        "FavoriteCity",
        back_populates="city",
        cascade="all, delete-orphan",
    )
    weather_logs = db.relationship("WeatherQueryLog", back_populates="city")

    __table_args__ = (
        db.CheckConstraint("latitude BETWEEN -90 AND 90", name="valid_latitude"),
        db.CheckConstraint("longitude BETWEEN -180 AND 180", name="valid_longitude"),
    )

    def to_dict(self, *, favorite: bool = False) -> dict[str, Any]:
        return {
            "id": self.id,
            "slug": self.slug,
            "name": self.name,
            "province": self.province,
            "country": self.country,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "timezone": self.timezone,
            "favorite": favorite,
        }


class FavoriteCity(db.Model):
    __tablename__ = "favorite_cities"

    id = db.Column(db.Integer, primary_key=True)
    city_id = db.Column(
        db.Integer,
        db.ForeignKey("cities.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    city = db.relationship("City", back_populates="favorites")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "city": self.city.to_dict(favorite=True),
            "created_at": isoformat(self.created_at),
        }


class WeatherQueryLog(db.Model):
    __tablename__ = "weather_query_logs"

    id = db.Column(db.Integer, primary_key=True)
    city_id = db.Column(
        db.Integer,
        db.ForeignKey("cities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    requested_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
    data_mode = db.Column(db.String(20), nullable=False)
    source = db.Column(db.String(80), nullable=False, default="Open-Meteo")
    updated_at = db.Column(db.String(80), nullable=False, default="")
    succeeded = db.Column(db.Boolean, nullable=False, default=True, index=True)
    error_summary = db.Column(db.String(500), nullable=False, default="")
    city = db.relationship("City", back_populates="weather_logs")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "city": self.city.to_dict() if self.city else None,
            "requested_at": isoformat(self.requested_at),
            "data_mode": self.data_mode,
            "source": self.source,
            "updated_at": self.updated_at,
            "succeeded": self.succeeded,
            "error_summary": self.error_summary,
        }

