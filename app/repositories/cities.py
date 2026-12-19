"""City and favorite-city persistence."""

from __future__ import annotations

from sqlalchemy.orm import joinedload

from app.errors import NotFoundError
from app.extensions import db
from app.models import City, FavoriteCity
from weather_app.cities import CITY_CATALOG, City as DomainCity


class CityRepository:
    def seed_catalog(self) -> int:
        added = 0
        for city in CITY_CATALOG.values():
            existing = City.query.filter_by(slug=city.slug).one_or_none()
            if existing is None:
                db.session.add(
                    City(
                        slug=city.slug,
                        name=city.name,
                        province=city.province,
                        country=city.country,
                        latitude=city.latitude,
                        longitude=city.longitude,
                        timezone=city.timezone,
                    )
                )
                added += 1
        db.session.flush()
        return added

    def get_by_slug(self, slug: str) -> City | None:
        return City.query.filter_by(slug=slug.strip().lower()).one_or_none()

    def get_or_raise(self, slug: str) -> City:
        city = self.get_by_slug(slug)
        if city is None:
            raise NotFoundError(f"城市 {slug} 不存在。", {"city": slug})
        return city

    def list_local(self, query: str = "", limit: int = 10) -> list[City]:
        statement = City.query
        if query:
            pattern = f"%{query.strip()}%"
            statement = statement.filter(
                db.or_(
                    City.name.ilike(pattern),
                    City.province.ilike(pattern),
                    City.slug.ilike(pattern),
                )
            )
        return statement.order_by(City.name).limit(limit).all()

    def to_domain(self, city: City) -> DomainCity:
        return DomainCity(
            slug=city.slug,
            name=city.name,
            province=city.province,
            country=city.country,
            latitude=city.latitude,
            longitude=city.longitude,
            timezone=city.timezone,
        )

    def add_favorite(self, city: City) -> FavoriteCity:
        favorite = FavoriteCity.query.filter_by(city_id=city.id).one_or_none()
        if favorite is None:
            favorite = FavoriteCity(city_id=city.id)
            db.session.add(favorite)
            db.session.flush()
        return favorite

    def remove_favorite(self, city: City) -> bool:
        favorite = FavoriteCity.query.filter_by(city_id=city.id).one_or_none()
        if favorite is None:
            return False
        db.session.delete(favorite)
        db.session.flush()
        return True

    def list_favorites(self) -> list[FavoriteCity]:
        return FavoriteCity.query.order_by(FavoriteCity.created_at.desc()).all()

    def favorite_slugs(self) -> set[str]:
        return {
            favorite.city.slug
            for favorite in FavoriteCity.query.options(
                joinedload(FavoriteCity.city)
            ).all()
        }

