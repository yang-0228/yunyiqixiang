"""JSON API routes."""

from __future__ import annotations

import io
import re
from datetime import date
from typing import Any

from flask import Blueprint, current_app, request, send_file
from sqlalchemy import text

from app.errors import ValidationError
from app.extensions import db
from app.http import (
    json_object,
    parse_iso_date,
    query_int,
    query_string,
    success_response,
)
from app.services.factory import ServiceContainer
from weather_app.wardrobe import CATEGORIES


api_bp = Blueprint("api", __name__, url_prefix="/api")
SLUG_PATTERN = re.compile(r"^[a-z0-9_-]{1,64}$")


def services() -> ServiceContainer:
    return current_app.extensions["services"]


def city_slug_value(value: str) -> str:
    normalized = value.strip().lower()
    if not SLUG_PATTERN.fullmatch(normalized):
        raise ValidationError("城市标识只能包含小写字母、数字、下划线和连字符。")
    return normalized


@api_bp.get("")
def api_index():
    return success_response(
        {
            "name": "WeatherWear API",
            "version": current_app.config["SYSTEM_VERSION"],
            "endpoints": [
                "/api/health",
                "/api/cities/search?q=上海",
                "/api/weather/shanghai?hours=24&days=15",
                "/api/preferences",
                "/api/wardrobe",
                "/api/favorites/cities",
                "/api/compare?cities=shanghai,beijing",
                "/api/trips",
                "/api/insights/shanghai",
                "/api/export/weather/shanghai?format=xlsx",
            ],
        }
    )


@api_bp.get("/health")
def health():
    db.session.execute(text("SELECT 1"))
    scheduler = current_app.extensions.get("scheduler")
    scheduler_state = current_app.extensions.get("scheduler_state")
    return success_response(
        {
            "status": "ok",
            "database": "ok",
            "offline_only": bool(current_app.config["WEATHER_OFFLINE_ONLY"]),
            "scheduler": {
                "enabled": bool(current_app.config["SCHEDULER_ENABLED"]),
                "running": bool(scheduler and scheduler.running),
                "last_started_at": getattr(scheduler_state, "last_started_at", None),
                "last_finished_at": getattr(scheduler_state, "last_finished_at", None),
                "last_results": getattr(scheduler_state, "last_results", {}),
            },
        }
    )


@api_bp.get("/cities")
def cities():
    query = query_string("q", default="", min_length=0, max_length=50) or ""
    limit = query_int("limit", default=10, minimum=1, maximum=20)
    items = services().cities.list_local(query, limit=limit)
    favorites = services().cities.favorite_slugs()
    return success_response(
        [city.to_dict(favorite=city.slug in favorites) for city in items]
    )


@api_bp.get("/cities/search")
def city_search():
    query = query_string(
        "q", required=True, min_length=1, max_length=50
    )
    limit = query_int("limit", default=5, minimum=1, maximum=10)
    return success_response(services().city_search.search(query, limit))


@api_bp.get("/weather/<slug>")
def weather(slug: str):
    slug = city_slug_value(slug)
    hours = query_int("hours", default=24, minimum=1, maximum=72)
    days = query_int("days", default=15, minimum=1, maximum=16)
    force_refresh = _query_bool("refresh", default=False)
    bundle = services().weather.get_weather(
        slug,
        hours=hours,
        days=days,
        force_refresh=force_refresh,
    )
    return success_response(
        bundle.payload["data"],
        meta=bundle.payload["meta"],
    )


@api_bp.get("/recommendations/<slug>")
def recommendations(slug: str):
    slug = city_slug_value(slug)
    bundle = services().weather.get_weather(slug)
    data = bundle.payload["data"]
    return success_response(
        {
            "city": data["city"],
            "weather_context": data["weather_context"],
            "comfort": data["comfort"],
            "recommendation": data["recommendation"],
        },
        meta=bundle.payload["meta"],
    )


@api_bp.get("/preferences")
def get_preferences():
    return success_response(services().preferences.get().to_dict())


@api_bp.put("/preferences")
def update_preferences():
    values = services().preferences.update(json_object())
    return success_response(values.to_dict())


@api_bp.get("/wardrobe")
def wardrobe_list():
    category = query_string("category", max_length=30)
    if category and category not in CATEGORIES:
        raise ValidationError("服饰类别参数无效。")
    favorites_only = _query_bool("favorite", default=False)
    items = services().wardrobe.list(
        category=category,
        favorites_only=favorites_only,
    )
    return success_response(items, meta={"count": len(items)})


@api_bp.post("/wardrobe")
def wardrobe_create():
    item = services().wardrobe.create(json_object())
    return success_response(item, status_code=201)


@api_bp.put("/wardrobe/<int:item_id>")
def wardrobe_update(item_id: int):
    item = services().wardrobe.update(item_id, json_object())
    return success_response(item)


@api_bp.delete("/wardrobe/<int:item_id>")
def wardrobe_delete(item_id: int):
    services().wardrobe.delete(item_id)
    return success_response({"deleted": True, "id": item_id})


@api_bp.post("/wardrobe/outfit")
def generate_outfit():
    payload = json_object()
    slug = payload.get("city_slug")
    if not isinstance(slug, str):
        raise ValidationError("city_slug 是必填字符串。")
    save = payload.get("save", False)
    favorite = payload.get("favorite", False)
    name = payload.get("name", "智能衣橱搭配")
    if not isinstance(save, bool) or not isinstance(favorite, bool):
        raise ValidationError("save 和 favorite 必须是布尔值。")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 120:
        raise ValidationError("name 长度必须在 1 到 120 个字符之间。")
    result = services().wardrobe.generate_outfit(
        city_slug_value(slug),
        name=name.strip(),
        save=save,
        is_favorite=favorite,
    )
    return success_response(result, status_code=201 if save else 200)


@api_bp.get("/outfits")
def outfit_list():
    favorites_only = _query_bool("favorite", default=False)
    items = services().wardrobe.list_outfits(favorites_only=favorites_only)
    return success_response(items, meta={"count": len(items)})


@api_bp.patch("/outfits/<int:outfit_id>/favorite")
def favorite_outfit(outfit_id: int):
    payload = json_object()
    value = payload.get("favorite")
    if not isinstance(value, bool):
        raise ValidationError("favorite 必须是布尔值。")
    return success_response(services().wardrobe.set_favorite(outfit_id, value))


@api_bp.delete("/outfits/<int:outfit_id>")
def delete_outfit(outfit_id: int):
    services().wardrobe.delete_outfit(outfit_id)
    return success_response({"deleted": True, "id": outfit_id})


@api_bp.get("/favorites/cities")
def favorite_cities():
    items = services().favorites.list_cities()
    return success_response(items, meta={"count": len(items)})


@api_bp.post("/favorites/cities/<slug>")
def add_favorite_city(slug: str):
    return success_response(
        services().favorites.add_city(city_slug_value(slug)),
        status_code=201,
    )


@api_bp.delete("/favorites/cities/<slug>")
def remove_favorite_city(slug: str):
    removed = services().favorites.remove_city(city_slug_value(slug))
    return success_response({"removed": removed, "slug": slug})


@api_bp.get("/favorites/outfits")
def favorite_outfits():
    items = services().favorites.list_outfits(favorites_only=True)
    return success_response(items, meta={"count": len(items)})


@api_bp.get("/compare")
def compare_cities():
    raw = query_string(
        "cities", required=True, min_length=3, max_length=260
    )
    city_slugs = [city_slug_value(value) for value in raw.split(",") if value.strip()]
    result = services().comparison.compare(city_slugs)
    return success_response(
        {"cities": result["cities"]},
        meta=result["meta"],
    )


@api_bp.get("/trips")
def trip_list():
    items = services().travel.list()
    return success_response(items, meta={"count": len(items)})


@api_bp.post("/trips")
def trip_create():
    payload = json_object()
    slug = payload.get("city_slug")
    activity = payload.get("activity_type", "casual")
    if not isinstance(slug, str):
        raise ValidationError("city_slug 是必填字符串。")
    if not isinstance(activity, str):
        raise ValidationError("activity_type 必须是字符串。")
    start_date = parse_iso_date(payload.get("start_date"), "start_date")
    end_date = parse_iso_date(payload.get("end_date"), "end_date")
    result = services().travel.create(
        city_slug=city_slug_value(slug),
        start_date=start_date,
        end_date=end_date,
        activity_type=activity,
        preferences=services().preferences.get(),
    )
    return success_response(result, status_code=201)


@api_bp.get("/trips/<int:trip_id>")
def trip_detail(trip_id: int):
    return success_response(services().travel.get(trip_id))


@api_bp.patch("/trips/<int:trip_id>/packing/<int:item_id>")
def toggle_packing(trip_id: int, item_id: int):
    payload = request.get_json(silent=True) if request.is_json else {}
    if payload is None:
        payload = {}
    if not isinstance(payload, dict):
        raise ValidationError("请求体必须是 JSON 对象。")
    checked = payload.get("checked")
    if checked is not None and not isinstance(checked, bool):
        raise ValidationError("checked 必须是布尔值。")
    return success_response(
        services().travel.toggle_packing(trip_id, item_id, checked)
    )


@api_bp.get("/insights/<slug>")
def insights(slug: str):
    slug = city_slug_value(slug)
    days = query_int("days", default=120, minimum=30, maximum=500)
    return success_response(services().insights.analyze(slug, days))


@api_bp.get("/history")
def query_history():
    limit = query_int("limit", default=20, minimum=1, maximum=100)
    items = services().history.recent(limit)
    return success_response(items, meta={"count": len(items)})


@api_bp.get("/export/weather/<slug>")
def export_weather(slug: str):
    slug = city_slug_value(slug)
    export_format = query_string(
        "format", required=True, min_length=3, max_length=4
    ).lower()
    bundle = services().weather.get_weather(slug)
    artifact = services().exports.weather_export(
        bundle.payload, export_format
    )
    return send_file(
        io.BytesIO(artifact.content),
        mimetype=artifact.mimetype,
        as_attachment=True,
        download_name=artifact.filename,
    )


@api_bp.get("/export/wardrobe")
def export_wardrobe():
    export_format = query_string(
        "format", default="xlsx", min_length=3, max_length=4
    ).lower()
    items = services().wardrobe.list()
    artifact = services().exports.wardrobe_export(items, export_format)
    return send_file(
        io.BytesIO(artifact.content),
        mimetype=artifact.mimetype,
        as_attachment=True,
        download_name=artifact.filename,
    )


@api_bp.get("/export/trips/<int:trip_id>")
def export_trip(trip_id: int):
    export_format = query_string(
        "format", default="xlsx", min_length=3, max_length=4
    ).lower()
    trip = services().travel.get(trip_id)
    artifact = services().exports.trip_export(trip, export_format)
    return send_file(
        io.BytesIO(artifact.content),
        mimetype=artifact.mimetype,
        as_attachment=True,
        download_name=artifact.filename,
    )


def _query_bool(name: str, *, default: bool) -> bool:
    raw = request.args.get(name)
    if raw is None:
        return default
    normalized = raw.strip().lower()
    if normalized in {"1", "true", "yes"}:
        return True
    if normalized in {"0", "false", "no"}:
        return False
    raise ValidationError(f"参数 {name} 必须是 true 或 false。")

