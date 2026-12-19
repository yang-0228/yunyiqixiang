"""Minimal browser pages for the architecture stage."""

from __future__ import annotations

from flask import Blueprint, current_app, render_template, request

from weather_app.cities import CITY_CATALOG, get_city


pages_bp = Blueprint("pages", __name__)


@pages_bp.get("/")
def index():
    city_slug = request.args.get("city", "shanghai").strip().lower()
    try:
        city = get_city(city_slug)
    except KeyError:
        city = CITY_CATALOG["shanghai"]
    return render_template(
        "index.html",
        offline_only=bool(current_app.config["WEATHER_OFFLINE_ONLY"]),
        current_city_slug=city.slug,
        current_city_name=city.name,
        active_page="dashboard",
    )


@pages_bp.get("/weather")
def weather_default():
    return weather_center("shanghai")


@pages_bp.get("/weather/<slug>")
def weather_center(slug: str):
    normalized = slug.strip().lower()
    city_name = {
        "shanghai": "上海",
        "beijing": "北京",
        "chengdu": "成都",
    }.get(normalized, "城市天气")
    return render_template(
        "weather.html",
        offline_only=bool(current_app.config["WEATHER_OFFLINE_ONLY"]),
        current_city_slug=normalized,
        current_city_name=city_name,
        active_page="weather",
    )


@pages_bp.get("/settings")
def settings():
    city = _requested_city()
    return render_template(
        "settings.html",
        offline_only=bool(current_app.config["WEATHER_OFFLINE_ONLY"]),
        current_city_slug=city.slug,
        current_city_name=city.name,
        active_page="settings",
    )


@pages_bp.get("/wardrobe")
def wardrobe():
    city = _requested_city()
    return render_template(
        "wardrobe.html",
        offline_only=bool(current_app.config["WEATHER_OFFLINE_ONLY"]),
        current_city_slug=city.slug,
        current_city_name=city.name,
        active_page="wardrobe",
    )


@pages_bp.get("/compare")
def compare():
    city = _requested_city()
    return render_template(
        "compare.html",
        offline_only=bool(current_app.config["WEATHER_OFFLINE_ONLY"]),
        current_city_slug=city.slug,
        current_city_name=city.name,
        active_page="compare",
    )


@pages_bp.get("/travel")
def travel():
    city = _requested_city()
    return render_template(
        "travel.html",
        offline_only=bool(current_app.config["WEATHER_OFFLINE_ONLY"]),
        current_city_slug=city.slug,
        current_city_name=city.name,
        active_page="travel",
    )


@pages_bp.get("/insights")
def insights():
    city = _requested_city()
    return render_template(
        "insights.html",
        offline_only=bool(current_app.config["WEATHER_OFFLINE_ONLY"]),
        current_city_slug=city.slug,
        current_city_name=city.name,
        active_page="insights",
    )


@pages_bp.get("/favorites")
def favorites():
    city = _requested_city()
    return render_template(
        "favorites.html",
        offline_only=bool(current_app.config["WEATHER_OFFLINE_ONLY"]),
        current_city_slug=city.slug,
        current_city_name=city.name,
        active_page="favorites",
    )


@pages_bp.get("/about")
def about():
    city = _requested_city()
    return render_template(
        "about.html",
        offline_only=bool(current_app.config["WEATHER_OFFLINE_ONLY"]),
        current_city_slug=city.slug,
        current_city_name=city.name,
        active_page="about",
    )


def _requested_city():
    city_slug = request.args.get("city", "shanghai").strip().lower()
    try:
        return get_city(city_slug)
    except KeyError:
        return CITY_CATALOG["shanghai"]

