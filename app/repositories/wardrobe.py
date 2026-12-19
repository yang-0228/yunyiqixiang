"""Wardrobe item persistence and domain mapping."""

from __future__ import annotations

from typing import Any

from app.errors import NotFoundError
from app.extensions import db
from app.models import WardrobeItem
from app.models.base import json_list, utcnow
from weather_app.wardrobe import WardrobeItem as DomainWardrobeItem


class WardrobeRepository:
    def list_active(
        self, *, category: str | None = None, favorites_only: bool = False
    ) -> list[WardrobeItem]:
        statement = WardrobeItem.query.filter_by(is_active=True)
        if category:
            statement = statement.filter_by(category=category)
        if favorites_only:
            statement = statement.filter_by(favorite=True)
        return statement.order_by(
            WardrobeItem.favorite.desc(), WardrobeItem.created_at.desc()
        ).all()

    def get_or_raise(self, item_id: int) -> WardrobeItem:
        item = db.session.get(WardrobeItem, item_id)
        if item is None or not item.is_active:
            raise NotFoundError(f"衣橱服饰 {item_id} 不存在。")
        return item

    def create(self, values: dict[str, Any]) -> WardrobeItem:
        item = WardrobeItem()
        self._apply(item, values)
        db.session.add(item)
        db.session.flush()
        return item

    def update(self, item: WardrobeItem, values: dict[str, Any]) -> WardrobeItem:
        self._apply(item, values)
        db.session.flush()
        return item

    def deactivate(self, item: WardrobeItem) -> None:
        item.is_active = False
        item.updated_at = utcnow()
        db.session.flush()

    def to_domain(self, item: WardrobeItem) -> DomainWardrobeItem:
        return DomainWardrobeItem(
            item_id=str(item.id),
            name=item.name,
            category=item.category,
            warmth_level=item.warmth_level,
            rain_proof=item.rain_proof,
            colors=tuple(json_list(item.colors)),
            seasons=tuple(json_list(item.seasons)),
            scenarios=tuple(json_list(item.scenarios)),
            favorite=item.favorite,
        )

    @staticmethod
    def _apply(item: WardrobeItem, values: dict[str, Any]) -> None:
        item.name = values["name"]
        item.category = values["category"]
        item.warmth_level = values["warmth_level"]
        item.rain_proof = values["rain_proof"]
        item.colors = list(values["colors"])
        item.seasons = list(values["seasons"])
        item.scenarios = list(values["scenarios"])
        item.notes = values.get("notes", "")
        item.favorite = bool(values.get("favorite", False))

