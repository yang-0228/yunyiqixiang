"""Historical weather insight service."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from app.errors import ApiError, ValidationError
from app.repositories import CityRepository
from weather_app.climate import cluster_weather_history


class InsightService:
    def __init__(self, city_repository: CityRepository, data_dir: str | Path) -> None:
        self.city_repository = city_repository
        self.data_dir = Path(data_dir)

    def analyze(self, city_slug: str, days: int = 120) -> dict[str, Any]:
        if not 30 <= days <= 500:
            raise ValidationError("历史分析天数必须在 30 到 500 之间。")
        city = self.city_repository.get_or_raise(city_slug)
        path = self.data_dir / "processed" / city.slug / "history.csv"
        if not path.exists():
            raise ApiError(
                "该城市暂无历史天气数据。",
                status_code=404,
                code="history_not_found",
            )
        frame = pd.read_csv(path)
        if len(frame) > days:
            frame = frame.tail(days).copy()
        result = cluster_weather_history(frame)
        anomalies = frame[
            (pd.to_numeric(frame["temp_max_c"], errors="coerce") >= 35)
            | (pd.to_numeric(frame["temp_min_c"], errors="coerce") <= -10)
            | (pd.to_numeric(frame["precip_sum_mm"], errors="coerce") >= 30)
        ]
        anomaly_items = []
        for _, row in anomalies.tail(20).iterrows():
            reasons = []
            if float(row["temp_max_c"]) >= 35:
                reasons.append("最高温度不低于 35 °C")
            if float(row["temp_min_c"]) <= -10:
                reasons.append("最低温度不高于 -10 °C")
            if float(row["precip_sum_mm"]) >= 30:
                reasons.append("日降水量不低于 30 mm")
            anomaly_items.append(
                {
                    "date": str(row["date"])[:10],
                    "temp_max_c": float(row["temp_max_c"]),
                    "temp_min_c": float(row["temp_min_c"]),
                    "precip_sum_mm": float(row["precip_sum_mm"]),
                    "reasons": reasons,
                }
            )
        return {
            "city": city.to_dict(),
            "period": {
                "start": str(frame["date"].iloc[0])[:10],
                "end": str(frame["date"].iloc[-1])[:10],
                "days": len(frame),
            },
            "summary": {
                "temp_mean_c": round(float(frame["temp_mean_c"].mean()), 2),
                "temp_min_c": round(float(frame["temp_min_c"].min()), 2),
                "temp_max_c": round(float(frame["temp_max_c"].max()), 2),
                "precipitation_total_mm": round(
                    float(frame["precip_sum_mm"].sum()), 2
                ),
                "anomaly_count": int(len(anomalies)),
            },
            "clusters": result.to_dict(),
            "anomalies": anomaly_items,
        }

