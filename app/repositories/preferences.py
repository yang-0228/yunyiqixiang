"""Local preference persistence."""

from __future__ import annotations

from app.extensions import db
from app.models import UserPreference
from weather_app.preferences import UserPreferences


class PreferenceRepository:
    def get_or_create(self) -> UserPreference:
        preference = db.session.get(UserPreference, 1)
        if preference is None:
            default = UserPreferences()
            preference = UserPreference(id=1)
            preference.update_from_domain(default)
            db.session.add(preference)
            db.session.flush()
        return preference

    def update(self, values: UserPreferences) -> UserPreference:
        preference = self.get_or_create()
        preference.update_from_domain(values)
        db.session.flush()
        return preference

