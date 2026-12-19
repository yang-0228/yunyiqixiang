"""Travel and packing-list persistence."""

from __future__ import annotations

from datetime import date
from typing import Any

from app.errors import NotFoundError
from app.extensions import db
from app.models import PackingItem, TripPlan


class TripRepository:
    def create(
        self,
        *,
        city_id: int,
        start_date: date,
        end_date: date,
        activity_type: str,
        daily_forecast: list[dict[str, Any]],
        packing_items: list[dict[str, Any]],
    ) -> TripPlan:
        trip = TripPlan(
            destination_city_id=city_id,
            start_date=start_date,
            end_date=end_date,
            activity_type=activity_type,
            daily_forecast=daily_forecast,
        )
        db.session.add(trip)
        db.session.flush()
        for item in packing_items:
            db.session.add(
                PackingItem(
                    trip_id=trip.id,
                    category=item["category"],
                    label=item["label"],
                    quantity=int(item.get("quantity", 1)),
                )
            )
        db.session.flush()
        return trip

    def get_or_raise(self, trip_id: int) -> TripPlan:
        trip = db.session.get(TripPlan, trip_id)
        if trip is None:
            raise NotFoundError(f"旅行计划 {trip_id} 不存在。")
        return trip

    def list(self) -> list[TripPlan]:
        return TripPlan.query.order_by(TripPlan.created_at.desc()).all()

    def get_packing_item(self, trip_id: int, item_id: int) -> PackingItem:
        item = PackingItem.query.filter_by(id=item_id, trip_id=trip_id).one_or_none()
        if item is None:
            raise NotFoundError(f"行李项目 {item_id} 不存在。")
        return item

    def toggle_packing_item(self, item: PackingItem) -> PackingItem:
        item.is_checked = not item.is_checked
        db.session.flush()
        return item

