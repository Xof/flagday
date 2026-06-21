"""Tests for `flag.<name> = value`, covering the type-conversion table
and the reserved-name guard."""

import pytest

from flagday import flag
from flagday.api import _MAX_NAME_LENGTH
from flagday.models import Flag


def test_write_true_stores_string_True() -> None:
    flag.feature_x = True
    assert Flag.objects.get(name="feature_x").value == "True"


def test_write_false_stores_empty_string() -> None:
    """Per the spec: Python False maps to '' so missing-vs-falsy stays distinct."""
    flag.feature_x = False
    assert Flag.objects.get(name="feature_x").value == ""


def test_write_none_stores_null() -> None:
    flag.feature_x = None
    assert Flag.objects.get(name="feature_x").value is None


def test_write_zero_stores_string_0() -> None:
    """The is/== subtlety: 0 is not False (identity), so 0 stringifies normally."""
    flag.feature_x = 0
    assert Flag.objects.get(name="feature_x").value == "0"


def test_write_one_stores_string_1() -> None:
    """Same subtlety on the True side: 1 is not True (identity)."""
    flag.feature_x = 1
    assert Flag.objects.get(name="feature_x").value == "1"


def test_write_string_stores_string_verbatim() -> None:
    flag.feature_x = "hello"
    assert Flag.objects.get(name="feature_x").value == "hello"


def test_write_int_stores_str_repr() -> None:
    flag.feature_x = 42
    assert Flag.objects.get(name="feature_x").value == "42"


def test_write_float_stores_str_repr() -> None:
    flag.feature_x = 3.14
    assert Flag.objects.get(name="feature_x").value == "3.14"


def test_second_write_updates_existing_row() -> None:
    flag.feature_x = "first"
    flag.feature_x = "second"
    assert Flag.objects.filter(name="feature_x").count() == 1
    assert Flag.objects.get(name="feature_x").value == "second"


def test_underscore_prefix_name_is_reserved() -> None:
    with pytest.raises(AttributeError) as exc_info:
        flag._private = "x"
    assert "_private" in str(exc_info.value)
    assert "reserved" in str(exc_info.value)


def test_method_name_is_reserved() -> None:
    """`set_from_json` is a real method on the singleton, so it's reserved."""
    with pytest.raises(AttributeError) as exc_info:
        flag.set_from_json = "x"  # type: ignore[assignment]
    assert "set_from_json" in str(exc_info.value)


def test_name_at_length_limit_is_accepted() -> None:
    name = "a" * _MAX_NAME_LENGTH
    setattr(flag, name, "ok")
    assert Flag.objects.get(name=name).value == "ok"


def test_name_over_length_limit_raises_value_error() -> None:
    """A name longer than the model's `name` column raises before any write,
    so behavior is consistent across backends rather than truncating (SQLite)
    or erroring at the DB layer (PostgreSQL)."""
    name = "a" * (_MAX_NAME_LENGTH + 1)
    with pytest.raises(ValueError) as exc_info:
        setattr(flag, name, "x")
    assert str(_MAX_NAME_LENGTH) in str(exc_info.value)
    assert Flag.objects.filter(name=name).count() == 0


def test_name_length_limit_matches_model() -> None:
    """The hardcoded `_MAX_NAME_LENGTH` must track `Flag.name`'s `max_length`;
    if the column ever changes, this fails instead of letting the two drift."""
    assert Flag._meta.get_field("name").max_length == _MAX_NAME_LENGTH
