"""Travel planning and packing-list application services."""

from __future__ import annotations

import math
from datetime import date
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

from app.errors import ValidationError
from app.extensions import db
from app.repositories import CityRepository, TripRepository
from app.services.weather import WeatherService
from weather_app.preferences import UserPreferences
from weather_app.recommendation import (
    WeatherContext,
    generate_clothing_recommendation,
)


ACTIVITY_TYPES = {"casual", "sightseeing", "outdoor", "business"}


class TravelService:
    def __init__(
        self,
        trip_repository: TripRepository,
        city_repository: CityRepository,
        weather_service: WeatherService,
    ) -> None:
        self.trip_repository = trip_repository
        self.city_repository = city_repository
        self.weather_service = weather_service

    def create(
        self,
        *,
        city_slug: str,
        start_date: date,
        end_date: date,
        activity_type: str,
        preferences: UserPreferences | None = None,
    ) -> dict[str, Any]:
        if end_date < start_date:
            raise ValidationError("结束日期不能早于开始日期。")
        if (end_date - start_date).days + 1 > 15:
            raise ValidationError("单次旅行规划最多支持 15 天。")
        if activity_type not in ACTIVITY_TYPES:
            raise ValidationError(
                "活动类型必须是 casual、sightseeing、outdoor 或 business。"
            )

        city = self.city_repository.get_or_raise(city_slug)
        bundle = self.weather_service.get_weather(city_slug, days=16)
        preferences = preferences or UserPreferences()
        if activity_type == "outdoor":
            preferences = UserPreferences(
                **{
                    **preferences.to_dict(),
                    "activity": "high",
                    "outdoor_duration": "long",
                    "transport": "walk",
                }
            )

        daily_records = bundle.payload["data"]["daily"]
        local_records: list[dict[str, Any]] = []
        for record in daily_records:
            local_date = _local_date(record.get("date"), city.timezone)
            if local_date is None:
                continue
            local_records.append({**record, "local_date": local_date})
        selected = [
            record
            for record in local_records
            if start_date <= record["local_date"] <= end_date
        ]
        if not selected:
            raise ValidationError("所选日期没有可用天气预报，请调整日期范围。")

        daily_forecast: list[dict[str, Any]] = []
        for record in selected:
            temp_max = _number(record.get("temp_max_c"))
            temp_min = _number(record.get("temp_min_c"))
            temperature = (
                (temp_max + temp_min) / 2.0
                if temp_max is not None and temp_min is not None
                else _number(record.get("temp_mean_c"))
            )
            if temperature is None:
                continue
            context = WeatherContext(
                temperature_c=temperature,
                apparent_temperature_c=None,
                relative_humidity_pct=bundle.context.relative_humidity_pct,
                wind_speed_kmh=_number(record.get("wind_max_kmh")),
                precipitation_probability_pct=_number(
                    record.get("precip_prob_max_pct")
                ),
                precipitation_mm=_number(record.get("precip_sum_mm")),
                uv_index=_number(record.get("uv_index_max")),
                aqi=bundle.context.aqi,
                temp_max_c=temp_max,
                temp_min_c=temp_min,
                city_name=city.name,
            )
            recommendation = generate_clothing_recommendation(context, preferences)
            risk_notes = [
                impact.message
                for impact in recommendation.impacts
                if impact.key in {"precipitation", "temperature_range"}
                and impact.severity >= 1
            ]
            daily_forecast.append(
                {
                    "date": record["local_date"].isoformat(),
                    "weather": record.get("weather_condition"),
                    "weather_code": record.get("weather_code"),
                    "temp_max_c": temp_max,
                    "temp_min_c": temp_min,
                    "precipitation_probability_pct": context.precipitation_probability_pct,
                    "temperature_range_c": (
                        temp_max - temp_min
                        if temp_max is not None and temp_min is not None
                        else None
                    ),
                    "risk_notes": risk_notes,
                    "recommendation": recommendation.to_dict(),
                    "approximation_note": (
                        "旅行日数据使用当日最高/最低温度和日尺度指标估算穿衣层级；"
                        "具体时段体感应以实时页面为准。"
                    ),
                }
            )

        if not daily_forecast:
            raise ValidationError("可用日预报缺少温度字段，无法生成旅行计划。")
        packing_items = _build_packing_list(
            daily_forecast, activity_type, len(daily_forecast)
        )
        trip = self.trip_repository.create(
            city_id=city.id,
            start_date=start_date,
            end_date=end_date,
            activity_type=activity_type,
            daily_forecast=daily_forecast,
            packing_items=packing_items,
        )
        db.session.commit()
        result = trip.to_dict()
        result["requested_days"] = (end_date - start_date).days + 1
        result["available_days"] = len(daily_forecast)
        if len(daily_forecast) < result["requested_days"]:
            result["warning"] = "部分日期超出当前预报范围，仅保存了可用日期。"
        return result

    def list(self) -> list[dict[str, Any]]:
        return [trip.to_dict() for trip in self.trip_repository.list()]

    def get(self, trip_id: int) -> dict[str, Any]:
        return self.trip_repository.get_or_raise(trip_id).to_dict()

    def toggle_packing(
        self, trip_id: int, item_id: int, checked: bool | None = None
    ) -> dict[str, Any]:
        item = self.trip_repository.get_packing_item(trip_id, item_id)
        if checked is None:
            item = self.trip_repository.toggle_packing_item(item)
        else:
            item.is_checked = checked
            db.session.flush()
        db.session.commit()
        return item.to_dict()


def _build_packing_list(
    daily_forecast: list[dict[str, Any]],
    activity_type: str,
    day_count: int,
) -> list[dict[str, Any]]:
    items: dict[tuple[str, str], int] = {}

    def add(category: str, label: str, quantity: int = 1) -> None:
        key = (category, label)
        items[key] = max(items.get(key, 0), quantity)

    add("衣物", "上装", min(5, max(2, math.ceil(day_count / 2))))
    add("衣物", "下装", min(4, max(2, math.ceil(day_count / 3))))
    add("衣物", "睡衣或贴身衣物", min(7, day_count + 1))
    add("鞋履", "舒适步行鞋", 1)

    all_items = [
        day["recommendation"]["items"]
        for day in daily_forecast
        if isinstance(day.get("recommendation"), dict)
    ]
    outerwear = {
        item for day in all_items for item in day.get("outerwear", [])
        if "不需要" not in item
    }
    rain_gear = {item for day in all_items for item in day.get("rain_gear", [])}
    accessories = {
        item
        for day in all_items
        for item in day.get("accessories", [])
        if not item.startswith("可选")
    }
    if outerwear:
        add("衣物", "可增减外套", 1)
    if rain_gear:
        add("雨具", "折叠伞或轻便雨衣", 1)
    if accessories:
        add("配件", "遮阳、保暖或吸汗配件", 1)
    add("电子用品", "手机充电器与移动电源", 1)
    add("证件杂物", "证件、纸巾和常用个人用品", 1)
    if activity_type == "outdoor":
        add("户外用品", "饮用水和轻便补给", 1)

    return [
        {
            "category": category,
            "label": label,
            "quantity": quantity,
        }
        for (category, label), quantity in items.items()
    ]


def _number(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _local_date(value: Any, timezone_name: str) -> date | None:
    try:
        timestamp = pd.Timestamp(value)
    except (TypeError, ValueError):
        return None
    if timestamp.tzinfo is None:
        timestamp = timestamp.tz_localize("UTC")
    return timestamp.tz_convert(ZoneInfo(timezone_name)).date()

