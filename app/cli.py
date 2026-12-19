"""Flask CLI commands for idempotent database setup."""

from __future__ import annotations

import click
from flask import Flask
from flask.cli import with_appcontext
from sqlalchemy import inspect, text

from app.extensions import db


def register_commands(app: Flask) -> None:
    app.cli.add_command(init_db_command)
    app.cli.add_command(seed_demo_command)
    app.cli.add_command(refresh_weather_command)


def initialize_database(*, seed_demo: bool = False) -> dict[str, int]:
    import app.models  # noqa: F401
    from app.models import WardrobeItem
    from app.repositories import CityRepository, PreferenceRepository

    db.create_all()
    _apply_compatible_column_migrations()
    city_repository = CityRepository()
    preference_repository = PreferenceRepository()
    added_cities = city_repository.seed_catalog()
    preference_repository.get_or_create()
    added_wardrobe = 0
    if seed_demo and WardrobeItem.query.count() == 0:
        samples = [
            ("基础长袖", "upper", 5, "none", ["白色"], ["spring", "autumn"], ["commute", "casual"]),
            ("厚针织衫", "upper", 3, "none", ["海军蓝"], ["winter"], ["commute", "outdoor"]),
            ("轻薄短袖", "upper", 7, "none", ["米色"], ["summer"], ["casual", "outdoor"]),
            ("常规长裤", "lower", 5, "light", ["黑色"], ["all"], ["commute", "outdoor"]),
            ("加绒长裤", "lower", 2, "none", ["灰色"], ["winter"], ["commute"]),
            ("防风外套", "outerwear", 4, "strong", ["藏青"], ["spring", "autumn"], ["outdoor", "commute"]),
            ("轻便运动鞋", "footwear", 5, "light", ["白色"], ["all"], ["casual", "outdoor"]),
            ("折叠伞", "rain_gear", 5, "strong", ["黑色"], ["all"], ["all"]),
        ]
        for name, category, warmth, rain, colors, seasons, scenarios in samples:
            db.session.add(
                WardrobeItem(
                    name=name,
                    category=category,
                    warmth_level=warmth,
                    rain_proof=rain,
                    colors=colors,
                    seasons=seasons,
                    scenarios=scenarios,
                )
            )
            added_wardrobe += 1
    db.session.commit()
    return {
        "cities_added": added_cities,
        "wardrobe_items_added": added_wardrobe,
    }


def _apply_compatible_column_migrations() -> None:
    """Apply additive migrations so older local databases keep working."""
    inspector = inspect(db.engine)
    if "wardrobe_items" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("wardrobe_items")}
    if "notes" not in columns:
        db.session.execute(
            text(
                "ALTER TABLE wardrobe_items "
                "ADD COLUMN notes TEXT NOT NULL DEFAULT ''"
            )
        )
        db.session.commit()


@click.command("init-db")
@with_appcontext
def init_db_command() -> None:
    """Create tables and seed the local city/preference baseline."""
    result = initialize_database(seed_demo=False)
    click.echo(
        "数据库初始化完成："
        f"新增城市 {result['cities_added']} 座，"
        "已确保本地偏好存在。"
    )


@click.command("seed-demo")
@with_appcontext
def seed_demo_command() -> None:
    """Seed idempotent demo wardrobe data without deleting existing records."""
    result = initialize_database(seed_demo=True)
    click.echo(
        "演示数据准备完成："
        f"新增城市 {result['cities_added']} 座，"
        f"新增服饰 {result['wardrobe_items_added']} 件。"
    )


@click.command("refresh-weather")
@with_appcontext
def refresh_weather_command() -> None:
    """Refresh all configured city weather caches once."""
    from flask import current_app
    from weather_app.cities import CITY_CATALOG

    services = current_app.extensions["services"]
    for slug in CITY_CATALOG:
        bundle = services.weather.get_weather(slug, force_refresh=True)
        click.echo(f"{slug}: {bundle.payload['meta']['mode']}")

