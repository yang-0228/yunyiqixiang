"""Travel plans and packing-list models."""

from __future__ import annotations

from datetime import date
from typing import Any

from app.extensions import db
from app.models.base import isoformat, json_list, utcnow


class TripPlan(db.Model):
    __tablename__ = "trip_plans"

    id = db.Column(db.Integer, primary_key=True)
    destination_city_id = db.Column(
        db.Integer,
        db.ForeignKey("cities.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    start_date = db.Column(db.Date, nullable=False, index=True)
    end_date = db.Column(db.Date, nullable=False, index=True)
    activity_type = db.Column(db.String(30), nullable=False, default="casual")
    daily_forecast = db.Column(db.JSON, nullable=False, default=list)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    packing_items = db.relationship(
        "PackingItem",
        back_populates="trip",
        cascade="all, delete-orphan",
        order_by="PackingItem.id",
    )
    destination_city = db.relationship("City")

    __table_args__ = (
        db.CheckConstraint("end_date >= start_date", name="valid_trip_dates"),
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "destination_city": self.destination_city.to_dict(),
            "start_date": date.isoformat(self.start_date),
            "end_date": date.isoformat(self.end_date),
            "activity_type": self.activity_type,
            "daily_forecast": json_list(self.daily_forecast),
            "created_at": isoformat(self.created_at),
            "packing_items": [item.to_dict() for item in self.packing_items],
        }


class PackingItem(db.Model):
    __tablename__ = "packing_items"

    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(
        db.Integer,
        db.ForeignKey("trip_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category = db.Column(db.String(40), nullable=False, index=True)
    label = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    is_checked = db.Column(db.Boolean, nullable=False, default=False)
    trip = db.relationship("TripPlan", back_populates="packing_items")

    __table_args__ = (
        db.CheckConstraint("quantity BETWEEN 1 AND 20", name="packing_quantity_range"),
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "category": self.category,
            "label": self.label,
            "quantity": self.quantity,
            "is_checked": self.is_checked,
        }

