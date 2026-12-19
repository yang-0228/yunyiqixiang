"""Flask application factory for WeatherWear."""

from __future__ import annotations

from pathlib import Path

from flask import Flask

from app.cli import register_commands
from app.config import BaseConfig
from app.errors import register_error_handlers
from app.extensions import db
from app.routes.api import api_bp
from app.routes.pages import pages_bp
from app.services.factory import build_services
from app.services.scheduler import start_scheduler


def create_app(config_object: type[BaseConfig] | object | None = None) -> Flask:
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_object or BaseConfig)
    app.config.setdefault(
        "SQLALCHEMY_DATABASE_URI",
        f"sqlite:///{Path(app.root_path).parent / 'instance' / 'weather_wardrobe.db'}",
    )
    app.json.ensure_ascii = False
    database_uri = str(app.config["SQLALCHEMY_DATABASE_URI"])
    if database_uri.startswith("sqlite:///") and ":memory:" not in database_uri:
        database_path = Path(database_uri.removeprefix("sqlite:///"))
        database_path.parent.mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    register_commands(app)
    register_error_handlers(app)
    app.register_blueprint(api_bp)
    app.register_blueprint(pages_bp)

    with app.app_context():
        services = build_services(app)
        app.extensions["services"] = services
        start_scheduler(app, services)

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; "
            "img-src 'self' data:; object-src 'none'; base-uri 'self'",
        )
        return response

    return app


__all__ = ["create_app"]

