"""Django AppConfig for flagday."""

from django.apps import AppConfig


class FlagdayConfig(AppConfig):
    name = "flagday"
    verbose_name = "Feature flags"
    # Set explicitly so flagday's migration uses BigAutoField regardless of the
    # host project's DEFAULT_AUTO_FIELD — keeps the app self-contained and its
    # already-generated migration consistent across projects.
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        # Fail fast on a misconfigured FLAGDAY_MISSING_FLAG_HANDLING at startup,
        # rather than waiting for the first missing-flag read to surface it (and
        # never surfacing it at all under the default mode). Only validates when
        # the setting is present; its absence means the documented default.
        from django.conf import settings
        from django.core.exceptions import ImproperlyConfigured

        from flagday.api import _VALID_MISSING_MODES

        mode = getattr(settings, "FLAGDAY_MISSING_FLAG_HANDLING", None)
        if mode is not None and mode not in _VALID_MISSING_MODES:
            raise ImproperlyConfigured(
                f"FLAGDAY_MISSING_FLAG_HANDLING={mode!r} is not valid; "
                f"expected one of {_VALID_MISSING_MODES}"
            )
