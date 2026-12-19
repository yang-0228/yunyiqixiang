"""Favorite city and outfit services."""

from __future__ import annotations

from app.extensions import db
from app.repositories import CityRepository, OutfitRepository


class FavoriteService:
    def __init__(
        self, city_repository: CityRepository, outfit_repository: OutfitRepository
    ) -> None:
        self.city_repository = city_repository
        self.outfit_repository = outfit_repository

    def list_cities(self) -> list[dict]:
        return [favorite.to_dict() for favorite in self.city_repository.list_favorites()]

    def add_city(self, slug: str) -> dict:
        city = self.city_repository.get_or_raise(slug)
        favorite = self.city_repository.add_favorite(city)
        db.session.commit()
        return favorite.to_dict()

    def remove_city(self, slug: str) -> bool:
        city = self.city_repository.get_or_raise(slug)
        removed = self.city_repository.remove_favorite(city)
        db.session.commit()
        return removed

    def list_outfits(self, favorites_only: bool = True) -> list[dict]:
        return [
            outfit.to_dict()
            for outfit in self.outfit_repository.list(favorites_only=favorites_only)
        ]

