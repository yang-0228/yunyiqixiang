"""Weather query orchestration for HTTP-facing services."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from app.errors import ApiError, ValidationError
from app.extensions import db
from app.repositories import CityRepository, PreferenceRepository, WeatherLogRepository
from app.services.serialization import (
    dataframe_records,
    overall_mode,
    single_record,
)
from weather_app.meteorology import ComfortResult, calculate_comfort
from weather_app.preferences import UserPreferences
from weather_app.processing import (
    clean_air_quality_bundle,
    clean_forecast_bundle,
)
from weather_app.recommendation import (
    ClothingRecommendation,
    WeatherContext,
    build_weather_context,
    generate_clothing_recommendation,
)
from weather_app.service import DataEnvelope, WeatherDataService


@dataclass(frozen=True)
class WeatherBundle:
    payload: dict[str, Any]
    recommendation: ClothingRecommendation
    context: WeatherContext


class ComfortService:
    def calculate(
        self, context: WeatherContext, preferences: UserPreferences
    ) -> ComfortResult:
        apparent = context.apparent_temperature_c
        if apparent is None:
            from weather_app.meteorology import calculate_apparent_temperature

            apparent = calculate_apparent_temperature(
                context.temperature_c,
                context.relative_humidity_pct,
                context.wind_speed_kmh,
            ).value_c
        return calculate_comfort(
            apparent_temperature_c=apparent,
            relative_humidity_pct=context.relative_humidity_pct,
            wind_speed_kmh=context.wind_speed_kmh,
            precipitation_probability_pct=context.precipitation_probability_pct,
            uv_index=context.uv_index,
            aqi=context.aqi,
        )


class RecommendationService:
    def generate(
        self, context: WeatherContext, preferences: UserPreferences
    ) -> ClothingRecommendation:
        return generate_clothing_recommendation(context, preferences)


class CitySearchService:
    def __init__(
        self,
        weather_service: WeatherDataService,
        city_repository: CityRepository,
        *,
        local_only: bool,
    ) -> None:
        self.weather_service = weather_service
        self.city_repository = city_repository
        self.local_only = local_only

    def search(self, query: str, limit: int = 5) -> dict[str, Any]:
        local = self.city_repository.list_local(query, limit=limit)
        favorite_slugs = self.city_repository.favorite_slugs()
        local_items = [
            {
                **city.to_dict(favorite=city.slug in favorite_slugs),
                "result_source": "local_catalog",
            }
            for city in local
        ]
        if self.local_only:
            return {
                "results": local_items,
                "mode": "local",
                "message": "当前使用本地城市目录。",
            }

        try:
            response = self.weather_service.provider.geocode(query, count=limit)
        except Exception as exc:
            return {
                "results": local_items,
                "mode": "local",
                "message": f"在线城市搜索不可用，已返回本地目录：{type(exc).__name__}",
            }

        remote_items = []
        known_by_coordinates = {
            (round(city.latitude, 3), round(city.longitude, 3)): city
            for city in local
        }
        for result in response.data.get("results", []):
            if not isinstance(result, dict):
                continue
            latitude = result.get("latitude")
            longitude = result.get("longitude")
            if not isinstance(latitude, (int, float)) or not isinstance(
                longitude, (int, float)
            ):
                continue
            known = known_by_coordinates.get(
                (round(float(latitude), 3), round(float(longitude), 3))
            )
            remote_items.append(
                {
                    "id": result.get("id"),
                    "slug": known.slug if known else None,
                    "name": result.get("name", query),
                    "province": result.get("admin1", ""),
                    "country": result.get("country", ""),
                    "latitude": latitude,
                    "longitude": longitude,
                    "timezone": result.get("timezone", "auto"),
                    "favorite": known.slug in favorite_slugs if known else False,
                    "result_source": "open_meteo_geocoding",
                }
            )
        return {
            "results": remote_items or local_items,
            "mode": "live",
            "message": "",
        }


class WeatherService:
    def __init__(
        self,
        data_service: WeatherDataService,
        city_repository: CityRepository,
        preference_repository: PreferenceRepository,
        log_repository: WeatherLogRepository,
        recommendation_service: RecommendationService,
    ) -> None:
        self.data_service = data_service
        self.city_repository = city_repository
        self.preference_repository = preference_repository
        self.log_repository = log_repository
        self.recommendation_service = recommendation_service

    def get_weather(
        self,
        city_slug: str,
        *,
        hours: int = 24,
        days: int = 15,
        preferences: UserPreferences | None = None,
        force_refresh: bool = False,
    ) -> WeatherBundle:
        city_record = self.city_repository.get_or_raise(city_slug)
        city = self.city_repository.to_domain(city_record)
        if preferences is None:
            preferences = self.preference_repository.get_or_create().to_domain()
            db.session.commit()

        try:
            forecast = self.data_service.get_forecast(
                city, force_live=force_refresh
            )
            try:
                air_quality = self.data_service.get_air_quality(
                    city, force_live=force_refresh
                )
                air_error = None
            except Exception as exc:
                air_quality = None
                air_error = f"空气质量暂不可用：{type(exc).__name__}"
        except Exception as exc:
            self.log_repository.add(
                city_id=city_record.id,
                mode="unavailable",
                source="Open-Meteo",
                updated_at="",
                succeeded=False,
                error_summary=str(exc),
            )
            db.session.commit()
            raise ApiError(
                "天气数据暂时不可用，请稍后重试。",
                status_code=503,
                code="weather_unavailable",
            ) from exc

        forecast_frames = clean_forecast_bundle(
            forecast.data,
            city,
            source=forecast.source,
            data_mode=forecast.mode,
            captured_at=_captured_at(forecast),
        )
        current_frame = forecast_frames["current"].frame
        raw_hourly = forecast_frames["hourly"].frame
        raw_daily = forecast_frames["daily"].frame
        if current_frame.empty or raw_hourly.empty or raw_daily.empty:
            raise ApiError(
                "天气数据不完整，无法生成页面结果。",
                status_code=503,
                code="incomplete_weather_data",
            )

        hourly = _future_hourly(raw_hourly, current_frame.iloc[0], hours)
        daily = _future_daily(raw_daily, current_frame.iloc[0], days)

        air_frames = None
        if air_quality is not None:
            air_frames = clean_air_quality_bundle(
                air_quality.data,
                city,
                source=air_quality.source,
                data_mode=air_quality.mode,
                captured_at=_captured_at(air_quality),
            )
        air_current_frame = (
            air_frames["current"].frame
            if air_frames
            else pd.DataFrame()
        )
        air_hourly_frame = (
            air_frames["hourly"].frame
            if air_frames
            else pd.DataFrame()
        )
        air_row = air_current_frame.iloc[0] if not air_current_frame.empty else pd.Series(dtype=object)
        context = build_weather_context(
            current_frame.iloc[0],
            hourly,
            daily,
            air_row,
        )
        recommendation = self.recommendation_service.generate(context, preferences)

        modes = [forecast.mode]
        dataset_modes = {"forecast": forecast.mode}
        if air_quality is not None:
            modes.append(air_quality.mode)
            dataset_modes["air_quality"] = air_quality.mode
        else:
            dataset_modes["air_quality"] = "unavailable"
        mode = overall_mode(modes)

        payload = {
            "city": city_record.to_dict(
                favorite=city_record.slug
                in self.city_repository.favorite_slugs()
            ),
            "current": single_record(current_frame),
            "hourly": dataframe_records(hourly),
            "daily": dataframe_records(daily),
            "air_quality": {
                "current": single_record(air_current_frame),
                "hourly": dataframe_records(air_hourly_frame, limit=24),
                "warning": air_error,
            },
            "weather_context": context.to_dict(),
            "comfort": recommendation.comfort.to_dict(),
            "recommendation": recommendation.to_dict(),
        }
        meta = {
            "mode": mode,
            "stale": mode != "live",
            "source": forecast.source,
            "updated_at": forecast.updated_at,
            "dataset_modes": dataset_modes,
        }
        self.log_repository.add(
            city_id=city_record.id,
            mode=mode,
            source=forecast.source,
            updated_at=forecast.updated_at,
            succeeded=True,
            error_summary=air_error or "",
        )
        db.session.commit()
        return WeatherBundle(
            payload={"data": payload, "meta": meta},
            recommendation=recommendation,
            context=context,
        )

    def get_recommendation_only(
        self, city_slug: str, preferences: UserPreferences | None = None
    ) -> WeatherBundle:
        return self.get_weather(city_slug, preferences=preferences)


def _captured_at(envelope: DataEnvelope) -> str:
    requested_at = envelope.metadata.get("requested_at")
    return str(requested_at or envelope.updated_at)


def _future_hourly(
    hourly: pd.DataFrame, current: pd.Series, hours: int
) -> pd.DataFrame:
    frame = hourly.copy()
    now = pd.Timestamp(current["time"])
    frame["_utc"] = pd.to_datetime(frame["time"], errors="coerce", utc=True)
    now_utc = now.tz_convert("UTC") if now.tzinfo else now.tz_localize("UTC")
    selected = frame[frame["_utc"] >= now_utc].head(hours).drop(columns="_utc")
    if selected.empty:
        selected = frame.head(hours).drop(columns="_utc")
    return selected.reset_index(drop=True)


def _future_daily(
    daily: pd.DataFrame, current: pd.Series, days: int
) -> pd.DataFrame:
    frame = daily.copy()
    now = pd.Timestamp(current["time"])
    local_date = now.tz_convert(now.tzinfo).date() if now.tzinfo else now.date()
    frame["_utc"] = pd.to_datetime(frame["date"], errors="coerce", utc=True)
    frame["_date"] = frame["_utc"].dt.tz_convert(now.tzinfo).dt.date
    selected = frame[frame["_date"] >= local_date].head(days).drop(
        columns=["_utc", "_date"]
    )
    if selected.empty:
        selected = frame.head(days).drop(columns=["_utc", "_date"])
    return selected.reset_index(drop=True)

