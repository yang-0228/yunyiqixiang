"""HTTP response and request validation helpers."""

from __future__ import annotations

from datetime import date
from typing import Any

from flask import jsonify, request

from app.errors import ValidationError


def success_response(
    data: Any,
    *,
    meta: dict[str, Any] | None = None,
    status_code: int = 200,
):
    return (
        jsonify({"ok": True, "data": data, "meta": meta or {}}),
        status_code,
    )


def json_object() -> dict[str, Any]:
    if not request.is_json:
        raise ValidationError("请求体必须使用 application/json。")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ValidationError("请求体必须是 JSON 对象。")
    return payload


def query_string(
    name: str,
    *,
    required: bool = False,
    default: str | None = None,
    min_length: int = 1,
    max_length: int = 100,
) -> str | None:
    value = request.args.get(name, default)
    if value is None or str(value).strip() == "":
        if required:
            raise ValidationError(f"缺少查询参数 {name}。")
        return None
    text = str(value).strip()
    if not min_length <= len(text) <= max_length:
        raise ValidationError(
            f"参数 {name} 长度必须在 {min_length} 到 {max_length} 之间。"
        )
    return text


def query_int(
    name: str,
    *,
    default: int,
    minimum: int,
    maximum: int,
) -> int:
    raw = request.args.get(name, default)
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"参数 {name} 必须是整数。") from exc
    if not minimum <= value <= maximum:
        raise ValidationError(
            f"参数 {name} 必须在 {minimum} 到 {maximum} 之间。"
        )
    return value


def parse_iso_date(value: Any, field_name: str) -> date:
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} 必须是 YYYY-MM-DD 格式。")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError(f"{field_name} 必须是 YYYY-MM-DD 格式。") from exc

