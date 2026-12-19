"""Multi-city comparison service."""

from __future__ import annotations

from app.errors import ValidationError
from app.services.weather import WeatherService


class ComparisonService:
    def __init__(self, weather_service: WeatherService) -> None:
        self.weather_service = weather_service

    def compare(self, city_slugs: list[str]) -> dict:
        normalized = list(dict.fromkeys(slug.strip().lower() for slug in city_slugs))
        if not 2 <= len(normalized) <= 4:
            raise ValidationError("多城市比较需要选择 2 到 4 个不同城市。")
        cities = []
        modes = []
        latest_updates = []
        for slug in normalized:
            bundle = self.weather_service.get_weather(slug, hours=24, days=1)
            data = bundle.payload["data"]
            modes.append(bundle.payload["meta"]["mode"])
            latest_updates.append(bundle.payload["meta"]["updated_at"])
            cities.append(
                {
                    "city": data["city"],
                    "current": data["current"],
                    "weather_context": data["weather_context"],
                    "air_quality": data["air_quality"]["current"],
                    "comfort": data["comfort"],
                    "thermal_level": data["recommendation"]["thermal_level"],
                    "thermal_label": data["recommendation"]["thermal_label"],
                    "items": data["recommendation"]["items"],
                }
            )
        return {
            "cities": cities,
            "meta": {
                "mode": (
                    "snapshot"
                    if "snapshot" in modes
                    else "cache"
                    if "cache" in modes
                    else "live"
                ),
                "source": "Open-Meteo",
                "updated_at": min(latest_updates),
                "stale": any(mode != "live" for mode in modes),
            },
        }

