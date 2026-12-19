"""Application exceptions and consistent JSON error responses."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException


@dataclass
class ApiError(Exception):
    message: str
    status_code: int = 422
    code: str = "validation_error"
    details: dict[str, Any] = field(default_factory=dict)


class NotFoundError(ApiError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            status_code=404,
            code="not_found",
            details=details or {},
        )


class ValidationError(ApiError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            status_code=422,
            code="validation_error",
            details=details or {},
        )


def error_response(
    code: str,
    message: str,
    status_code: int,
    details: dict[str, Any] | None = None,
) -> tuple[Any, int]:
    return (
        jsonify(
            {
                "ok": False,
                "error": {
                    "code": code,
                    "message": message,
                    "details": details or {},
                },
                "meta": {},
            }
        ),
        status_code,
    )


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        if request.path.startswith("/api/"):
            return error_response(
                error.code,
                error.message,
                error.status_code,
                error.details,
            )
        return (
            render_template(
                "error.html",
                status_code=error.status_code,
                title="操作未完成",
                message=error.message,
            ),
            error.status_code,
        )

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        if request.path.startswith("/api/"):
            messages = {
                404: "请求的接口不存在。",
                405: "该接口不支持当前请求方法。",
            }
            return error_response(
                f"http_{error.code}",
                messages.get(error.code, "请求无法完成。"),
                error.code or 500,
            )
        messages = {
            404: ("页面不存在", "没有找到这个页面，可能链接已失效。"),
            405: ("请求方式不支持", "当前页面不支持这个操作。"),
        }
        title, message = messages.get(
            error.code, ("请求无法完成", "请返回上一页后重试。")
        )
        return (
            render_template(
                "error.html",
                status_code=error.code or 500,
                title=title,
                message=message,
            ),
            error.code or 500,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        app.logger.error("Unhandled application error: %s", type(error).__name__)
        if request.path.startswith("/api/"):
            return error_response(
                "internal_error",
                "系统暂时无法完成操作，请稍后重试。",
                500,
            )
        return (
            render_template(
                "error.html",
                status_code=500,
                title="系统暂时无法完成操作",
                message="请稍后重试，或返回首页继续使用其他功能。",
            ),
            500,
        )

