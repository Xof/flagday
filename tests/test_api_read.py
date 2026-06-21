"""Tests for `flag.<name>` read behavior, including all four modes of
`FLAGDAY_MISSING_FLAG_HANDLING` and the underscore short-circuit."""

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings
from pytest_django.fixtures import DjangoAssertNumQueries

from flagday import flag
from flagday.exceptions import FlagdayNoSuchFlagException
from flagday.models import Flag


def test_existing_flag_returns_stored_string() -> None:
    Flag.objects.create(name="motd", value="hello")
    assert flag.motd == "hello"


def test_missing_flag_default_is_false() -> None:
    """Default behavior — no FLAGDAY_MISSING_FLAG_HANDLING set."""
    assert flag.does_not_exist is False


@override_settings(FLAGDAY_MISSING_FLAG_HANDLING="return_false")
def test_missing_flag_return_false() -> None:
    assert flag.does_not_exist is False


@override_settings(FLAGDAY_MISSING_FLAG_HANDLING="return_empty")
def test_missing_flag_return_empty() -> None:
    assert flag.does_not_exist == ""


@override_settings(FLAGDAY_MISSING_FLAG_HANDLING="return_none")
def test_missing_flag_return_none() -> None:
    assert flag.does_not_exist is None


@override_settings(FLAGDAY_MISSING_FLAG_HANDLING="exception")
def test_missing_flag_exception() -> None:
    with pytest.raises(FlagdayNoSuchFlagException) as exc_info:
        flag.does_not_exist  # noqa: B018
    assert exc_info.value.flag_name == "does_not_exist"
    assert "does_not_exist" in str(exc_info.value)


@override_settings(FLAGDAY_MISSING_FLAG_HANDLING="not_a_real_mode")
def test_invalid_handling_mode_raises_improperly_configured() -> None:
    with pytest.raises(ImproperlyConfigured) as exc_info:
        flag.does_not_exist  # noqa: B018
    assert "not_a_real_mode" in str(exc_info.value)


def test_underscore_name_short_circuits_without_db_query(
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    """Underscore-prefixed names raise AttributeError immediately,
    without issuing a DB query. This is what protects internal Python
    machinery from being treated as flag lookups."""
    with django_assert_num_queries(0), pytest.raises(AttributeError):
        flag._private  # noqa: B018


def test_dunder_name_short_circuits_without_db_query(
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    with django_assert_num_queries(0), pytest.raises(AttributeError):
        flag.__nonexistent_dunder__  # noqa: B018


def test_reading_method_name_returns_the_method_not_a_flag(
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    """A name that resolves to a real method on the singleton (here
    `set_from_json`) returns that method on read: normal Python attribute
    resolution wins, so `__getattr__` never fires and no DB query is issued.
    The reserved-name *rejection* (AttributeError) applies to writes and to
    `set_from_json` keys, not to reads — this test pins that contract so the
    README's "Reading flags" description can't drift back out of sync."""
    with django_assert_num_queries(0):
        assert callable(flag.set_from_json)
