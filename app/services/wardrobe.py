"""Wardrobe CRUD and outfit generation services."""

from __future__ import annotations

from typing import Any

from app.errors import ValidationError
from app.extensions import db
from app.repositories import OutfitRepository, WardrobeRepository
from app.services.weather import WeatherService
from weather_app.wardrobe import (
    CATEGORIES,
    RAIN_PROOF_LEVELS,
    SCENARIOS,
    SEASONS,
    build_wardrobe_outfit,
)


class WardrobeService:
    def __init__(
        self,
        wardrobe_repository: WardrobeRepository,
        outfit_repository: OutfitRepository,
        weather_service: WeatherService,
    ) -> None:
        self.wardrobe_repository = wardrobe_repository
        self.outfit_repository = outfit_repository
        self.weather_service = weather_service

    def list(
        self, *, category: str | None = None, favorites_only: bool = False
    ) -> list[dict[str, Any]]:
        return [
            item.to_dict()
            for item in self.wardrobe_repository.list_active(
                category=category, favorites_only=favorites_only
            )
        ]

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        values = self._validate(payload)
        item = self.wardrobe_repository.create(values)
        db.session.commit()
        return item.to_dict()

    def update(self, item_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        item = self.wardrobe_repository.get_or_raise(item_id)
        current = item.to_dict()
        merged = {**current, **payload}
        values = self._validate(merged)
        self.wardrobe_repository.update(item, values)
        db.session.commit()
        return item.to_dict()

    def delete(self, item_id: int) -> None:
        item = self.wardrobe_repository.get_or_raise(item_id)
        self.wardrobe_repository.deactivate(item)
        db.session.commit()

    def generate_outfit(
        self,
        city_slug: str,
        *,
        name: str = "智能衣橱搭配",
        save: bool = False,
        is_favorite: bool = False,
    ) -> dict[str, Any]:
        bundle = self.weather_service.get_weather(city_slug)
        domain_items = [
            self.wardrobe_repository.to_domain(item)
            for item in self.wardrobe_repository.list_active()
        ]
        outfit = build_wardrobe_outfit(
            domain_items,
            bundle.recommendation,
        )
        result: dict[str, Any] = {
            "outfit": outfit.to_dict(),
            "thermal_level": bundle.recommendation.thermal_level,
            "recommendation_reasons": [
                item.to_dict() for item in bundle.recommendation.reasons
            ],
            "persisted_id": None,
        }
        if save:
            if not outfit.selections:
                raise ValidationError("衣橱中没有可用于保存的服饰。")
            plan = self.outfit_repository.create(
                name=name[:120],
                thermal_level=bundle.recommendation.thermal_level,
                wardrobe_outfit=outfit,
                weather_summary=bundle.context.to_dict(),
                is_favorite=is_favorite,
            )
            db.session.commit()
            result["persisted_id"] = plan.id
        return result

    def list_outfits(self, favorites_only: bool = False) -> list[dict[str, Any]]:
        return [
            plan.to_dict()
            for plan in self.outfit_repository.list(favorites_only=favorites_only)
        ]

    def set_favorite(self, outfit_id: int, value: bool) -> dict[str, Any]:
        plan = self.outfit_repository.get_or_raise(outfit_id)
        self.outfit_repository.set_favorite(plan, value)
        db.session.commit()
        return plan.to_dict()

    def delete_outfit(self, outfit_id: int) -> None:
        plan = self.outfit_repository.get_or_raise(outfit_id)
        self.outfit_repository.delete(plan)
        db.session.commit()

    @staticmethod
    def _validate(payload: dict[str, Any]) -> dict[str, Any]:
        name = payload.get("name")
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 100:
            raise ValidationError("服饰名称长度必须在 1 到 100 个字符之间。")
        category = payload.get("category")
        if category not in CATEGORIES:
            raise ValidationError(
                "服饰类别必须是上装、下装、外套、鞋履、配件或雨具。",
                {"allowed": sorted(CATEGORIES)},
            )
        try:
            warmth_level = int(payload.get("warmth_level"))
        except (TypeError, ValueError) as exc:
            raise ValidationError("保暖等级必须是 1 到 7 的整数。") from exc
        if not 1 <= warmth_level <= 7:
            raise ValidationError("保暖等级必须在 1 到 7 之间。")
        rain_proof = payload.get("rain_proof")
        if rain_proof not in RAIN_PROOF_LEVELS:
            raise ValidationError("防雨性必须是 none、light 或 strong。")

        def string_list(
            field: str, allowed: set[str], *, maximum: int
        ) -> list[str]:
            values = payload.get(field)
            if (
                not isinstance(values, list)
                or not values
                or len(values) > maximum
                or any(
                    not isinstance(value, str)
                    or not 1 <= len(value.strip()) <= 30
                    for value in values
                )
            ):
                raise ValidationError(
                    f"{field} 必须是包含 1 到 {maximum} 个非空字符串的列表。"
                )
            normalized = list(dict.fromkeys(value.strip() for value in values))
            invalid = [value for value in normalized if value not in allowed]
            if invalid:
                raise ValidationError(
                    f"{field} 包含不支持的值。",
                    {"invalid": invalid, "allowed": sorted(allowed)},
                )
            return normalized

        colors = payload.get("colors")
        if (
            not isinstance(colors, list)
            or not 1 <= len(colors) <= 5
            or any(
                not isinstance(color, str) or not 1 <= len(color.strip()) <= 30
                for color in colors
            )
        ):
            raise ValidationError("colors 必须是包含 1 到 5 个非空字符串的列表。")
        favorite = payload.get("favorite", False)
        if not isinstance(favorite, bool):
            raise ValidationError("favorite 必须是布尔值。")
        notes = payload.get("notes", "")
        if not isinstance(notes, str) or len(notes) > 500:
            raise ValidationError("notes 必须是不超过 500 个字符的字符串。")
        return {
            "name": name.strip(),
            "category": category,
            "warmth_level": warmth_level,
            "rain_proof": rain_proof,
            "colors": list(dict.fromkeys(color.strip() for color in colors)),
            "seasons": string_list("seasons", SEASONS, maximum=5),
            "scenarios": string_list("scenarios", SCENARIOS, maximum=7),
            "notes": notes.strip(),
            "favorite": favorite,
        }

