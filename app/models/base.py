"""Shared model helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def isoformat(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def json_list(value: Any) -> list:
    return value if isinstance(value, list) else []


def json_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}

