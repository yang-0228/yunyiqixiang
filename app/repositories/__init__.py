"""Persistence repositories."""

from app.repositories.cities import CityRepository
from app.repositories.outfits import OutfitRepository
from app.repositories.preferences import PreferenceRepository
from app.repositories.travels import TripRepository
from app.repositories.wardrobe import WardrobeRepository
from app.repositories.weather_logs import WeatherLogRepository

__all__ = [
    "CityRepository",
    "OutfitRepository",
    "PreferenceRepository",
    "TripRepository",
    "WardrobeRepository",
    "WeatherLogRepository",
]

