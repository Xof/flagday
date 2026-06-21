"""Public API for flagday: the ``flag`` singleton.

The class is stateless by design — every method does its own DB lookup
(no caching in v1). Lazy model imports inside each method avoid
``AppRegistryNotReady`` errors when something imports ``flagday.api``
before Django's app registry has finished initialising.

Deliberate: *every* import here (stdlib and Django alike) is method-local,
not just the registry-sensitive ``flagday.models`` one. Keeping them all
local means ``import flagday`` pulls in no Django machinery until a flag is
actually touched — the package stays import-light and bootstrap-safe. The
cost is a per-call ``sys.modules`` lookup, which is negligible.
"""

from typing import Any

# Missing-flag read sentinels, keyed by FLAGDAY_MISSING_FLAG_HANDLING mode.
# "exception" is handled separately (it raises rather than returning a value),
# so the full set of valid modes is *derived* from these keys plus "exception" —
# one source of truth, no second list to keep in sync.
_MISSING_SENTINELS: dict[str, bool | str | None] = {
    "return_false": False,
    "return_empty": "",
    "return_none": None,
}
_VALID_MISSING_MODES = (*_MISSING_SENTINELS, "exception")

# Mirrors ``Flag.name``'s ``max_length``. Held as a constant (rather than read
# from the model field) so the write-path length check stays off ``_meta`` and
# out of the model's typing; ``test_name_length_limit_matches_model`` pins the
# two together so they cannot silently drift.
_MAX_NAME_LENGTH = 255


def _convert_for_storage(value: object) -> str | None:
    """Apply the spec's Python-to-storage type conversion.

    Identity comparisons against True / False are intentional: the spec
    treats only the singletons specially, so 0 and 1 stringify normally.
    """
    if value is False:
        return ""
    if value is True:
        return "True"
    if value is None:
        return None
    return str(value)


class _FlagAccess:
    """Backs the module-level ``flag`` singleton. Stateless by design.

    Forward-compat invariant: every public method name on this class is
    permanently reserved as a flag name — reads resolve to the method, and
    writes / ``set_from_json`` keys are rejected. Adding a public method
    therefore *retroactively* shadows any existing flag of that name, so treat
    it as a breaking change. If the method surface ever needs to grow, namespace
    it off the flag space (e.g. a ``flag.bulk`` sub-object) rather than adding a
    bare method here.
    """

    def _is_reserved(self, name: str) -> bool:
        # Underscore-prefixed (catches dunders too) or an actual attribute
        # of this class (i.e. a method like set_from_json).
        return name.startswith("_") or hasattr(type(self), name)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            # Short-circuit: don't go to the DB for dunder/private lookups.
            raise AttributeError(name)

        from django.conf import settings
        from django.core.exceptions import ImproperlyConfigured

        from flagday.exceptions import FlagdayNoSuchFlagException
        from flagday.models import Flag

        try:
            return Flag.objects.get(name=name).value
        except Flag.DoesNotExist:
            # A missing flag is an expected, configurable outcome — not an error.
            # `from None` on the raises below suppresses the DoesNotExist chain so
            # callers who opt into exception mode get a clean, single traceback.
            mode = getattr(settings, "FLAGDAY_MISSING_FLAG_HANDLING", "return_false")
            if mode in _MISSING_SENTINELS:
                return _MISSING_SENTINELS[mode]
            if mode == "exception":
                raise FlagdayNoSuchFlagException(name) from None
            raise ImproperlyConfigured(
                f"FLAGDAY_MISSING_FLAG_HANDLING={mode!r} is not valid; "
                f"expected one of {_VALID_MISSING_MODES}"
            ) from None

    def __setattr__(self, name: str, value: object) -> None:
        if self._is_reserved(name):
            raise AttributeError(f"{name!r} is reserved and cannot be used as a flag name")
        # Enforce the column limit here, before the DB write, so the failure mode
        # is identical on every backend (SQLite would silently truncate, while
        # PostgreSQL would raise DataError) rather than leaking storage behavior.
        if len(name) > _MAX_NAME_LENGTH:
            raise ValueError(
                f"flag name of length {len(name)} exceeds the {_MAX_NAME_LENGTH}-character limit"
            )

        from flagday.models import Flag

        converted = _convert_for_storage(value)
        Flag.objects.update_or_create(name=name, defaults={"value": converted})

    def set_from_json(self, blob: str | bytes | bytearray) -> None:
        import json

        from django.db import transaction

        from flagday.exceptions import FlagdayInvalidJSONException
        from flagday.models import Flag

        if not isinstance(blob, (str, bytes, bytearray)):
            raise FlagdayInvalidJSONException(
                f"set_from_json expects a JSON str/bytes/bytearray; got {type(blob).__name__}"
            )

        try:
            parsed = json.loads(blob)
        except json.JSONDecodeError as exc:
            raise FlagdayInvalidJSONException(f"malformed JSON: {exc}") from exc

        if isinstance(parsed, dict):
            objects = [parsed]
        elif isinstance(parsed, list):
            for index, element in enumerate(parsed):
                if not isinstance(element, dict):
                    raise FlagdayInvalidJSONException(
                        f"list element at index {index} is "
                        f"{type(element).__name__}, expected object"
                    )
            objects = parsed
        else:
            raise FlagdayInvalidJSONException(
                f"expected JSON object or list of objects, got {type(parsed).__name__}"
            )

        # Two-phase by design: validate the *entire* payload into `pairs` first,
        # then write. Rejecting malformed input before any DB call means the
        # common error case never half-writes (no reliance on rollback), leaving
        # the atomic block below to guard only a genuine mid-write DB failure.
        # The ordering is the invariant — validation must fully precede the writes.
        pairs: list[tuple[str, str | None]] = []
        for obj_index, obj in enumerate(objects):
            for key, raw_value in obj.items():
                if self._is_reserved(key):
                    raise FlagdayInvalidJSONException(
                        f"object {obj_index}: key {key!r} is reserved"
                    )
                if len(key) > _MAX_NAME_LENGTH:
                    raise FlagdayInvalidJSONException(
                        f"object {obj_index}: key of length {len(key)} exceeds "
                        f"the {_MAX_NAME_LENGTH}-character limit"
                    )
                if not isinstance(raw_value, (str, bool, int, float)) and raw_value is not None:
                    raise FlagdayInvalidJSONException(
                        f"object {obj_index}, key {key!r}: value of type "
                        f"{type(raw_value).__name__} is not a JSON scalar"
                    )
                pairs.append((key, _convert_for_storage(raw_value)))

        # One transaction so a real DB failure on the Nth write rolls back writes
        # 1..N-1 (exercised by test_late_db_failure_rolls_back_earlier_writes).
        with transaction.atomic():
            for key, converted in pairs:
                Flag.objects.update_or_create(name=key, defaults={"value": converted})


flag = _FlagAccess()
