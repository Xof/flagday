"""Smoke tests: the package imports cleanly and basic objects resolve."""

import flagday


def test_version() -> None:
    assert flagday.__version__ == "1.0.0"


def test_flag_singleton_exists() -> None:
    assert flagday.flag is not None


def test_flag_model_resolves_via_pep_562() -> None:
    """`flagday.Flag` is exposed via module-level __getattr__ to avoid
    importing the model before Django's app registry is ready. This
    test confirms the lazy lookup actually returns the model class."""
    from django.db.models import Model

    assert issubclass(flagday.Flag, Model)


def test_flagday_has_no_attribute_for_unknown_name() -> None:
    """The PEP 562 __getattr__ should raise AttributeError for unknown names."""
    import pytest as _pytest

    with _pytest.raises(AttributeError):
        flagday.NotARealAttribute  # noqa: B018
