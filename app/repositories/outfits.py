"""Saved outfit-plan persistence."""

from __future__ import annotations

from app.errors import NotFoundError
from app.extensions import db
from app.models import OutfitItem, OutfitPlan
from weather_app.wardrobe import WardrobeOutfit


class OutfitRepository:
    def create(
        self,
        *,
        name: str,
        thermal_level: int,
        wardrobe_outfit: WardrobeOutfit,
        weather_summary: dict,
        is_favorite: bool = False,
    ) -> OutfitPlan:
        plan = OutfitPlan(
            name=name,
            thermal_level=thermal_level,
            match_score=wardrobe_outfit.match_score,
            weather_summary=weather_summary,
            is_favorite=is_favorite,
        )
        db.session.add(plan)
        db.session.flush()
        for selection in wardrobe_outfit.selections:
            db.session.add(
                OutfitItem(
                    outfit_id=plan.id,
                    item_id=int(selection.item.item_id),
                    category=selection.category,
                )
            )
        db.session.flush()
        return plan

    def get_or_raise(self, outfit_id: int) -> OutfitPlan:
        plan = db.session.get(OutfitPlan, outfit_id)
        if plan is None:
            raise NotFoundError(f"穿搭方案 {outfit_id} 不存在。")
        return plan

    def list(self, favorites_only: bool = False) -> list[OutfitPlan]:
        statement = OutfitPlan.query
        if favorites_only:
            statement = statement.filter_by(is_favorite=True)
        return statement.order_by(OutfitPlan.created_at.desc()).all()

    def set_favorite(self, plan: OutfitPlan, value: bool) -> OutfitPlan:
        plan.is_favorite = value
        db.session.flush()
        return plan

    def delete(self, plan: OutfitPlan) -> None:
        db.session.delete(plan)
        db.session.flush()

