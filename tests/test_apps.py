"""Tests for `FlagdayConfig.ready()` — the startup validation of
`FLAGDAY_MISSING_FLAG_HANDLING`. The read path also validates the setting, but
`ready()` is what makes a typo fail fast at boot instead of lying dormant."""

import pytest
from django.apps import apps
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings


def _run_ready() -> None:
    apps.get_app_config("flagday").ready()


def test_ready_accepts_absent_setting() -> None:
    """No setting → the documented default applies; ready() is a no-op."""
    _run_ready()


def test_ready_accepts_valid_mode() -> None:
    with override_settings(FLAGDAY_MISSING_FLAG_HANDLING="return_none"):
        _run_ready()


@override_settings(FLAGDAY_MISSING_FLAG_HANDLING="not_a_real_mode")
def test_ready_rejects_invalid_mode() -> None:
    with pytest.raises(ImproperlyConfigured) as exc_info:
        _run_ready()
    assert "not_a_real_mode" in str(exc_info.value)
