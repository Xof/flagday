"""Django AppConfig for flagday."""

from django.apps import AppConfig


class FlagdayConfig(AppConfig):
    name = "flagday"
    verbose_name = "Feature flags"
    default_auto_field = "django.db.models.BigAutoField"
