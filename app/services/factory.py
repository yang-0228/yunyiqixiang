"""Dependency construction for Flask services."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from flask import Flask

from app.repositories import (
    CityRepository,
    OutfitRepository,
    PreferenceRepository,
    TripRepository,
    WardrobeRepository,
    WeatherLogRepository,
)
from app.services.comparison import ComparisonService
from app.services.exports import ExportService
from app.services.favorites import FavoriteService
from app.services.history import HistoryService
from app.services.insights import InsightService
from app.services.preferences import PreferenceService
from app.services.travel import TravelService
from app.services.wardrobe import WardrobeService
from app.services.weather import (
    CitySearchService,
    RecommendationService,
    WeatherService,
)
from weather_app.cache import FileCache
from weather_app.errors import NetworkRequestError
from weather_app.providers import OpenMeteoProvider, ProviderResponse
from weather_app.service import WeatherDataService
from weather_app.snapshots import SnapshotStore


class OfflineOnlyProvider:
    """Instant failure provider used for deterministic offline tests."""

    def geocode(self, *args, **kwargs) -> ProviderResponse:
        raise NetworkRequestError("offline-only test provider")

    def get_forecast(self, *args, **kwargs) -> ProviderResponse:
        raise NetworkRequestError("offline-only test provider")

    def get_air_quality(self, *args, **kwargs) -> ProviderResponse:
        raise NetworkRequestError("offline-only test provider")

    def get_archive(self, *args, **kwargs) -> ProviderResponse:
        raise NetworkRequestError("offline-only test provider")


@dataclass(frozen=True)
class ServiceContainer:
    city_search: CitySearchService
    weather: WeatherService
    preferences: PreferenceService
    wardrobe: WardrobeService
    favorites: FavoriteService
    travel: TravelService
    insights: InsightService
    exports: ExportService
    comparison: ComparisonService
    history: HistoryService
    cities: CityRepository
    trips: TripRepository
    logs: WeatherLogRepository


def build_services(app: Flask) -> ServiceContainer:
    if app.config["WEATHER_OFFLINE_ONLY"]:
        provider: Any = OfflineOnlyProvider()
    else:
        provider = OpenMeteoProvider(
            timeout=(
                float(app.config["WEATHER_REQUEST_TIMEOUT_CONNECT"]),
                float(app.config["WEATHER_REQUEST_TIMEOUT_READ"]),
            ),
            max_retries=int(app.config["WEATHER_MAX_RETRIES"]),
            backoff_base=0.5,
            backoff_cap=4.0,
        )

    data_service = WeatherDataService(
        provider,
        FileCache(app.config["CACHE_DIR"]),
        SnapshotStore(app.config["SNAPSHOT_DIR"]),
    )
    city_repository = CityRepository()
    preference_repository = PreferenceRepository()
    wardrobe_repository = WardrobeRepository()
    outfit_repository = OutfitRepository()
    trip_repository = TripRepository()
    log_repository = WeatherLogRepository()
    recommendation_service = RecommendationService()
    weather_service = WeatherService(
        data_service,
        city_repository,
        preference_repository,
        log_repository,
        recommendation_service,
    )
    wardrobe_service = WardrobeService(
        wardrobe_repository,
        outfit_repository,
        weather_service,
    )
    return ServiceContainer(
        city_search=CitySearchService(
            data_service,
            city_repository,
            local_only=bool(app.config["CITY_SEARCH_LOCAL_ONLY"]),
        ),
        weather=weather_service,
        preferences=PreferenceService(preference_repository),
        wardrobe=wardrobe_service,
        favorites=FavoriteService(city_repository, outfit_repository),
        travel=TravelService(trip_repository, city_repository, weather_service),
        insights=InsightService(city_repository, app.config["DATA_DIR"]),
        exports=ExportService(),
        comparison=ComparisonService(weather_service),
        history=HistoryService(log_repository),
        cities=city_repository,
        trips=trip_repository,
        logs=log_repository,
    )

