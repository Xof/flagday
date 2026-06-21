"""Tests for `flag.set_from_json(...)` covering happy paths,
atomicity, and every error branch."""

import json
from typing import Any

import pytest

from flagday import flag
from flagday.api import _MAX_NAME_LENGTH
from flagday.exceptions import FlagdayInvalidJSONException
from flagday.models import Flag

# Happy paths ----------------------------------------------------------


def test_single_object() -> None:
    flag.set_from_json('{"a": "1", "b": true}')
    assert Flag.objects.get(name="a").value == "1"
    assert Flag.objects.get(name="b").value == "True"


def test_list_of_objects() -> None:
    flag.set_from_json('[{"a": "1"}, {"b": "2"}]')
    assert Flag.objects.get(name="a").value == "1"
    assert Flag.objects.get(name="b").value == "2"


def test_mixed_scalar_value_types() -> None:
    flag.set_from_json('{"s": "hi", "i": 7, "f": 1.5, "t": true, "x": false, "n": null}')
    assert Flag.objects.get(name="s").value == "hi"
    assert Flag.objects.get(name="i").value == "7"
    assert Flag.objects.get(name="f").value == "1.5"
    assert Flag.objects.get(name="t").value == "True"
    assert Flag.objects.get(name="x").value == ""
    assert Flag.objects.get(name="n").value is None


def test_bytes_input_accepted() -> None:
    flag.set_from_json(b'{"a": "1"}')
    assert Flag.objects.get(name="a").value == "1"


def test_bytearray_input_accepted() -> None:
    flag.set_from_json(bytearray(b'{"a": "1"}'))
    assert Flag.objects.get(name="a").value == "1"


# All-or-nothing semantics --------------------------------------------


def test_validation_failure_writes_nothing() -> None:
    """If any element in the input is invalid, NO writes are persisted.

    Note: the production code validates the entire input before entering
    `transaction.atomic()`, so this test exercises the validate-first
    invariant rather than the atomic block's rollback. The user-visible
    guarantee — invalid input never leaves the DB half-written — holds
    either way.
    """
    starting_count = Flag.objects.count()
    with pytest.raises(FlagdayInvalidJSONException):
        flag.set_from_json('[{"a": "1"}, {"b": [1, 2, 3]}]')
    assert Flag.objects.count() == starting_count


# Error paths ----------------------------------------------------------


def test_non_str_or_bytes_input_raises() -> None:
    with pytest.raises(FlagdayInvalidJSONException) as exc_info:
        flag.set_from_json({"already": "a dict"})  # type: ignore[arg-type]
    assert "JSON" in str(exc_info.value)


def test_malformed_json_raises() -> None:
    with pytest.raises(FlagdayInvalidJSONException) as exc_info:
        flag.set_from_json('{"a": ')
    assert "malformed" in str(exc_info.value).lower()


def test_top_level_scalar_raises() -> None:
    with pytest.raises(FlagdayInvalidJSONException) as exc_info:
        flag.set_from_json('"just a string"')
    assert "object" in str(exc_info.value).lower()


def test_list_with_non_object_element_raises() -> None:
    with pytest.raises(FlagdayInvalidJSONException) as exc_info:
        flag.set_from_json('[{"a": "1"}, "not an object"]')
    assert "index 1" in str(exc_info.value)


def test_reserved_key_raises() -> None:
    with pytest.raises(FlagdayInvalidJSONException) as exc_info:
        flag.set_from_json('{"_private": "x"}')
    assert "_private" in str(exc_info.value)
    assert "reserved" in str(exc_info.value)


def test_method_name_key_is_reserved() -> None:
    with pytest.raises(FlagdayInvalidJSONException) as exc_info:
        flag.set_from_json('{"set_from_json": "x"}')
    assert "set_from_json" in str(exc_info.value)


def test_non_scalar_value_raises() -> None:
    with pytest.raises(FlagdayInvalidJSONException) as exc_info:
        flag.set_from_json('{"a": [1, 2, 3]}')
    assert "scalar" in str(exc_info.value).lower()


def test_nested_object_value_raises() -> None:
    with pytest.raises(FlagdayInvalidJSONException) as exc_info:
        flag.set_from_json('{"a": {"nested": "object"}}')
    assert "scalar" in str(exc_info.value).lower()


def test_key_at_length_limit_is_accepted() -> None:
    name = "k" * _MAX_NAME_LENGTH
    flag.set_from_json(json.dumps({name: "1"}))
    assert Flag.objects.get(name=name).value == "1"


def test_key_over_length_limit_raises() -> None:
    name = "k" * (_MAX_NAME_LENGTH + 1)
    with pytest.raises(FlagdayInvalidJSONException) as exc_info:
        flag.set_from_json(json.dumps({name: "1"}))
    assert str(_MAX_NAME_LENGTH) in str(exc_info.value)
    assert Flag.objects.filter(name=name).count() == 0


def test_late_db_failure_rolls_back_earlier_writes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercises the `transaction.atomic()` rollback that the validate-first
    test above can't reach: validation passes, the first key is written, then
    the *second* write fails — and the whole batch must roll back, leaving
    nothing persisted. Patches `update_or_create` to fail on the second call."""
    real_update_or_create = Flag.objects.update_or_create
    calls = {"n": 0}

    def failing_update_or_create(*args: Any, **kwargs: Any) -> Any:
        calls["n"] += 1
        if calls["n"] == 1:
            return real_update_or_create(*args, **kwargs)
        raise RuntimeError("simulated DB failure on the second write")

    monkeypatch.setattr(Flag.objects, "update_or_create", failing_update_or_create)

    starting = Flag.objects.count()
    with pytest.raises(RuntimeError):
        flag.set_from_json('[{"first": "1"}, {"second": "2"}]')
    assert Flag.objects.count() == starting
    assert Flag.objects.filter(name="first").count() == 0
