# Architecture

flagday is a Django reusable app that exposes database-backed feature flags through one stateless, module-level singleton, `flag`. The single fact to hold before anything else: **every flag read is its own DB query — no cache, no in-memory state, and the singleton carries no instance attributes.**

## Component map

The authoritative enumeration. THEORY.md cross-references this; it is not duplicated there.

| Component | Responsibility | Entry points |
|---|---|---|
| `src/flagday/api.py` | The `flag` singleton (`_FlagAccess`): attribute read/write, `set_from_json`, Python→storage conversion, reserved-name + length guards. This module is the product. | `flag`, `_FlagAccess.__getattr__`, `.__setattr__`, `.set_from_json`, `_convert_for_storage` |
| `src/flagday/models.py` | The `Flag` model: unique `name` (`CharField(255)`), nullable `value` (`TextField`). | `Flag` |
| `src/flagday/exceptions.py` | Public exception hierarchy. | `FlagdayException`, `FlagdayNoSuchFlagException`, `FlagdayInvalidJSONException` |
| `src/flagday/apps.py` | `AppConfig`; validates `FLAGDAY_MISSING_FLAG_HANDLING` at startup. | `FlagdayConfig.ready` |
| `src/flagday/context_processors.py` | Adapter that puts `flag` in the template context. | `flag(request)` |
| `src/flagday/__init__.py` | Public API surface; lazy `Flag` via PEP 562 `__getattr__`. | `__getattr__`, `__all__` |
| `src/flagday/migrations/0001_initial.py` | Creates the `flagday_flag` table. | — |
| `tests/` | pytest-django suite; in-memory SQLite; `INSTALLED_APPS = ["flagday"]`. | `tests/settings.py`, `tests/conftest.py` |

## Invariants

The authoritative list. THEORY.md supplies the "why" for each; it does not restate them.

- **`flagday.models` is never imported at module load of `flagday` or `flagday.api`.** Breaks: `AppRegistryNotReady` during Django's app-loading bootstrap — flagday is in `INSTALLED_APPS`, so its package is imported before the model registry is ready. All model access is method-local (`from flagday.models import Flag` inside the method).
- **`flag` is stateless and holds no instance attributes.** Breaks: thread-safety and the "every read hits the DB" contract. `__setattr__` rejects every `_`-prefixed name, so the instance cannot acquire state even by accident.
- **`value` distinguishes SQL `NULL` from `''`.** `None`→NULL, `False`→`''`, absent row→neither. Breaks: the ability to tell *missing* from *explicitly false*. Do not "fix" `null=True` on the text field.
- **Python→storage conversion compares by identity (`is True` / `is False`), not equality.** Breaks: `0` and `1` would collapse into `''` and `"True"`; they must stringify as `"0"` / `"1"`.
- **Every public method name on `_FlagAccess` is permanently reserved as a flag name.** Breaks, silently and retroactively: adding a public method shadows any existing flag of that name (reads return the method; writes/JSON-keys start rejecting it). Adding a public method to the singleton is a breaking change.
- **`set_from_json` validates the entire payload before opening `transaction.atomic()`.** Breaks: invalid input can half-write. Validation must fully precede the write loop.
- **The valid set of `FLAGDAY_MISSING_FLAG_HANDLING` modes has one source: `_MISSING_SENTINELS` keys plus `"exception"`.** Breaks: the read-path dispatch and the startup validator disagreeing about what is valid.
- **`_MAX_NAME_LENGTH` (255) mirrors `Flag.name`'s `max_length`.** Breaks: drift between the pre-write length check and the column. Pinned by `test_name_length_limit_matches_model`.

## Landmines

Non-obvious constraints a cold worker will get wrong.

- **Reading `flag.set_from_json` returns the bound method, not a flag.** `__getattr__` only fires when normal attribute lookup fails, so a name that resolves to a real method can never be read as a flag. The reserved-name *rejection* (`AttributeError`) is enforced on **writes and `set_from_json` keys only**, never on reads.
- **`_`-prefixed and dunder reads short-circuit to `AttributeError` with no DB query.** This is load-bearing: it stops Python's own probes (`__deepcopy__`, `__reduce_ex__`, template/`hasattr` checks) from turning into flag lookups. Do not remove the underscore guard in `__getattr__`.
- **Over-long names raise *before* any DB call** — `ValueError` on `flag.x = ...`, `FlagdayInvalidJSONException` on a JSON key — so the failure is identical on every backend (SQLite silently truncates; PostgreSQL raises `DataError`). Do not move the length check after the write.
- **An invalid `FLAGDAY_MISSING_FLAG_HANDLING` is caught in two places by design:** at startup (`ready()`) and on a missing-flag read. Both are needed — `override_settings` in tests bypasses `ready()`, so the read-path check still has to exist.
- **There is intentionally nothing to invalidate.** No cache, no signals, no cached properties. Do not add caching "for performance"; it is a documented non-goal for v1 (callers wrap their own).
- **`flag` is constructed at import of `api.py` (`flag = _FlagAccess()`)** but touches no Django machinery until first use — every Django/stdlib import inside its methods is method-local on purpose. Hoisting them to module scope reintroduces the bootstrap problem (`models`) or makes `import flagday` pull in Django eagerly.

## Flow

- **Read** — `flag.name` → `__getattr__` → (`_`-prefixed? → `AttributeError`, no DB) → `Flag.objects.get(name=...).value`; on `DoesNotExist`, branch on `FLAGDAY_MISSING_FLAG_HANDLING`.
- **Write** — `flag.name = v` → `__setattr__` → reserved-name guard → length guard → `_convert_for_storage(v)` → `Flag.objects.update_or_create`.
- **Bulk** — `flag.set_from_json(blob)` → `json.loads` → validate every key/value into `pairs` → one `transaction.atomic()` write loop over `pairs`.
- **Template** — `flagday.context_processors.flag` injects the same singleton; `{% if flag.x %}` resolves through the read path above.

## Where to change X

Pointers, not explanations — the reasoning is in THEORY.md.

- **Add/alter a missing-flag mode:** `_MISSING_SENTINELS` in `api.py` (read dispatch, the error message, and `ready()` validation all derive from it).
- **Change the Python→storage mapping:** `_convert_for_storage` in `api.py` (shared by the write path and `set_from_json`).
- **Add a public operation:** read the reserved-name invariant first — a bare method on `_FlagAccess` is a breaking change. See THEORY.md §"Reserved names" for the namespacing escape hatch.
- **Change the name length limit:** `_MAX_NAME_LENGTH` *and* `Flag.name.max_length` together (the sync test enforces the pair).
- **Add a field to the model:** `models.py` + a new migration; mind the NULL/`''` invariant if it is another "value-like" column.

---

For why any of this is the way it is, see [THEORY.md](THEORY.md). For install, usage, and the public API reference, see [README.md](README.md).
