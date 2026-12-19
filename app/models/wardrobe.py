"""Wardrobe items and saved outfit plans."""

from __future__ import annotations

from typing import Any

from app.extensions import db
from app.models.base import isoformat, json_dict, json_list, utcnow


class WardrobeItem(db.Model):
    __tablename__ = "wardrobe_items"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    category = db.Column(db.String(30), nullable=False, index=True)
    warmth_level = db.Column(db.Integer, nullable=False, index=True)
    rain_proof = db.Column(db.String(20), nullable=False, default="none")
    colors = db.Column(db.JSON, nullable=False, default=list)
    seasons = db.Column(db.JSON, nullable=False, default=list)
    scenarios = db.Column(db.JSON, nullable=False, default=list)
    notes = db.Column(db.Text, nullable=False, default="")
    favorite = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )

    outfit_links = db.relationship(
        "OutfitItem",
        back_populates="wardrobe_item",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        db.CheckConstraint(
            "warmth_level BETWEEN 1 AND 7", name="wardrobe_warmth_range"
        ),
        db.CheckConstraint(
            "rain_proof IN ('none', 'light', 'strong')",
            name="wardrobe_rain_values",
        ),
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "item_id": str(self.id),
            "name": self.name,
            "category": self.category,
            "warmth_level": self.warmth_level,
            "rain_proof": self.rain_proof,
            "colors": json_list(self.colors),
            "seasons": json_list(self.seasons),
            "scenarios": json_list(self.scenarios),
            "notes": self.notes or "",
            "favorite": self.favorite,
            "is_active": self.is_active,
            "created_at": isoformat(self.created_at),
            "updated_at": isoformat(self.updated_at),
        }


class OutfitPlan(db.Model):
    __tablename__ = "outfit_plans"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, default="智能衣橱搭配")
    thermal_level = db.Column(db.Integer, nullable=False)
    match_score = db.Column(db.Float, nullable=False, default=0.0)
    weather_summary = db.Column(db.JSON, nullable=False, default=dict)
    is_favorite = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    items = db.relationship(
        "OutfitItem",
        back_populates="outfit",
        cascade="all, delete-orphan",
        order_by="OutfitItem.category",
    )

    __table_args__ = (
        db.CheckConstraint(
            "thermal_level BETWEEN 1 AND 7", name="outfit_thermal_range"
        ),
        db.CheckConstraint(
            "match_score BETWEEN 0 AND 1", name="outfit_score_range"
        ),
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "thermal_level": self.thermal_level,
            "match_score": self.match_score,
            "weather_summary": json_dict(self.weather_summary),
            "is_favorite": self.is_favorite,
            "created_at": isoformat(self.created_at),
            "items": [
                {
                    "category": link.category,
                    "item": link.wardrobe_item.to_dict(),
                }
                for link in self.items
            ],
        }


class OutfitItem(db.Model):
    __tablename__ = "outfit_items"

    outfit_id = db.Column(
        db.Integer,
        db.ForeignKey("outfit_plans.id", ondelete="CASCADE"),
        primary_key=True,
    )
    item_id = db.Column(
        db.Integer,
        db.ForeignKey("wardrobe_items.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    category = db.Column(db.String(30), nullable=False)
    outfit = db.relationship("OutfitPlan", back_populates="items")
    wardrobe_item = db.relationship("WardrobeItem", back_populates="outfit_links")

