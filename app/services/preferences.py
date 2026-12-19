"""Preference application service."""

from __future__ import annotations

from typing import Any

from app.errors import ValidationError
from app.extensions import db
from app.repositories import PreferenceRepository
from weather_app.preferences import PreferenceValidationError, UserPreferences


class PreferenceService:
    def __init__(self, repository: PreferenceRepository) -> None:
        self.repository = repository

    def get(self) -> UserPreferences:
        preference = self.repository.get_or_create()
        db.session.commit()
        return preference.to_domain()

    def update(self, payload: dict[str, Any]) -> UserPreferences:
        try:
            values = UserPreferences.from_dict(payload)
        except (PreferenceValidationError, TypeError) as exc:
            raise ValidationError(str(exc)) from exc
        preference = self.repository.update(values)
        db.session.commit()
        return preference.to_domain()

