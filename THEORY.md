# Theory of Operation

The reader this document is written for is a human engineer about to change flagday. It explains *why* the code is shaped the way it is, so you can reason about a change the code didn't anticipate without first reading every line. The enumerated component map and the binding invariants live in [ARCHITECTURE.md](ARCHITECTURE.md); this document does not repeat them — it explains the reasoning behind them.

## Orientation

flagday answers one question — "is feature X on?" — with the smallest surface that can answer it correctly under concurrency: a single object, `flag`, whose *attributes are the flags*. You read `flag.maintenance_mode` and you write `flag.maintenance_mode = True`. Behind each access is exactly one database row and exactly one query.

The one idea everything else hangs off is **statelessness as a correctness choice, not a performance compromise.** Because `flag` holds no state and every read re-queries the database, a value written by one process is visible to every other process on its next read — with no cache-invalidation protocol to get wrong. That is the whole pitch: the hardest part of a feature-flag system (keeping every process's view consistent) is solved by refusing to cache. The price — a DB round-trip per read — is accepted deliberately and pushed onto the caller, who is told to wrap `flag` in their own cache if a hot path needs it (the README is explicit that flagday will not grow one in v1).

Internalize that trade and the rest of the design reads as consequences. The attribute-access ergonomics, the lazy imports, the reserved-name rules, the NULL/empty-string distinction — each is what "a thin, stateless accessor over one Django model, living inside `INSTALLED_APPS`" forces you into.

## How it's structured

The honest shape of the codebase: **`api.py` is the product, and everything else is either the one model it reads or Django plumbing to make that model reachable.** (Bare module list: ARCHITECTURE.md §Component map.)

- **`api.py`** holds `_FlagAccess` and the module-level singleton `flag = _FlagAccess()`. It is the only file with real logic: the read path (`__getattr__`), the write path (`__setattr__`), bulk loading (`set_from_json`), and the shared Python→storage converter. Reading this one file end to end is reading essentially the entire library.
- **`models.py`** is deliberately inert — a unique `name` and a nullable `value`, two `Meta` lines, and `__str__`. Its only non-trivial decision (`null=True` on `value`) is a contract decision, not a storage one; see Core ideas below.
- **`exceptions.py`** is split into its own module for a structural reason, not an organizational one: both `models.py` and `api.py` need to reference flagday exceptions, and keeping them in a third leaf module avoids an import cycle. `FlagdayException` is a public base so callers can `except FlagdayException` over the whole family.
- **`apps.py`** carries the only startup hook: `ready()` validates the one setting. Putting validation here (rather than at import time) is what lets it run *after* Django has assembled settings.
- **`context_processors.py`** is a four-line adapter. It exists only because Django's template layer wants a module-level callable registered by dotted path; the singleton itself is request-independent.
- **`__init__.py`** is the public façade. Its one subtlety is exposing `Flag` lazily through PEP 562 `__getattr__` — explained under Core ideas.

The boundary that matters is the one between `api.py` and `models.py`: all *behavior* lives in the accessor, the model is pure data. That is unusual for Django (behavior often lives on the model), and it is chosen so that the model stays a dumb, stable storage record while the policy — conversions, reserved names, missing-flag handling — concentrates in one reviewable place.

## Core ideas

### Attribute access as the API

`flag.x` / `flag.x = v` is implemented with `__getattr__` / `__setattr__` rather than `flag.get("x")` / `flag.set("x", v)`. The payoff is ergonomic and, crucially, free in templates: `{% if flag.maintenance_mode %}` works because Django template variable resolution already does attribute lookup. The cost is that the flag namespace now collides with two other namespaces — Python's attribute protocol (dunders, private names) and the singleton's own methods — and resolving those collisions safely is what the reserved-name machinery exists to do. So a large fraction of `api.py`'s apparent complexity is the bill for the attribute-access ergonomics.

### Statelessness and the no-cache stance

Covered in Orientation; the design consequence worth stating here is that statelessness is *enforced*, not merely observed. `__setattr__` rejects every `_`-prefixed name, which means the singleton can never accumulate instance attributes — there is structurally no place for cached state to hide. This is wrong for read-heavy hot paths (thousands of reads of the same flag per request), and the README says so plainly; the right answer there is a caller-side cache, which flagday deliberately does not provide.

### The NULL / empty-string / missing trichotomy

The conversion table (`False`→`''`, `True`→`"True"`, `None`→NULL, everything else→`str(value)`) exists to keep **three** states distinguishable in the stored data:

- the row is absent → the flag was never set,
- `value` is `NULL` → it was explicitly cleared (`None`),
- `value` is `''` → it is explicitly false.

This is the reason `value` is `null=True` despite that being a textbook Django smell (two "empty" values for a text column). The asymmetry is load-bearing for adopters who introspect the table directly and need to tell "false" from "cleared" from "never set." All reads return strings (or a missing-flag sentinel), so richer typing is the caller's job on the read side — a deliberate simplicity choice so the storage layer stays a plain, greppable string column.

The `is True` / `is False` identity checks in `_convert_for_storage` are the subtle half of this: only the boolean singletons get special treatment, so `0` and `1` (which are equal to `False`/`True` but not identical) stringify normally to `"0"` / `"1"`. Equality comparisons here would silently fold integers into the boolean cases.

### Lazy everything (the `AppRegistryNotReady` dance)

flagday lists itself in `INSTALLED_APPS`, so Django imports the `flagday` package during its app-loading bootstrap — before the model registry is ready. Importing `flagday.models` at that moment raises `AppRegistryNotReady`. Two mechanisms avoid it: `__init__.py` exposes `Flag` lazily via PEP 562 `__getattr__` (the model class is only resolved when something actually asks for `flagday.Flag`), and every method in `api.py` imports `Flag` locally rather than at module scope.

The local imports go further than strictly necessary — `json`, `transaction`, `settings`, and the exceptions are *also* method-local, not just `models`. That is a deliberate extension of the rule (confirmed during the v1 review): keeping every import method-local means `import flagday` pulls in no Django machinery at all until a flag is actually touched, so the package stays import-light and bootstrap-safe. The cost is a per-call `sys.modules` lookup, which is negligible.

### Reserved names

Two classes of names cannot be used as flags: anything starting with `_` (which would collide with Python's dunder/private protocol), and any name that resolves to a real method on the singleton (today only `set_from_json`). The mechanics differ between read and write, and the difference is the single most surprising thing in the codebase:

- On **write** (`flag.x = ...`) and on **`set_from_json` keys**, a reserved name is actively *rejected* (`AttributeError` / `FlagdayInvalidJSONException`).
- On **read** (`flag.x`), it cannot be rejected at all. `__getattr__` only runs when normal attribute lookup *fails*, so `flag.set_from_json` resolves to the method before `__getattr__` is ever consulted — and that is exactly what makes the documented `flag.set_from_json(...)` call work. A read that raised could not also be callable.

This asymmetry was litigated explicitly during the v1 review (PR #1): the documentation originally claimed reads of method-named flags raised, which is impossible to reconcile with the method being callable, so the *docs* were corrected and the behavior left as the only coherent option. The deeper consequence is a forward-compatibility hazard recorded as an invariant in ARCHITECTURE.md: **adding any public method to `_FlagAccess` retroactively steals that name from the flag space.** If the operation surface ever needs to grow, the escape hatch is to namespace new operations off the flag space (e.g. a `flag.bulk` sub-object) rather than adding bare methods.

## Design decisions and tradeoffs

Harvested from the v1.0.0 release design spec (authored 2026-04-25; the file was removed from the tree in the post-release cleanup but is recoverable from git history under `docs/superpowers/specs/`), the README, the code comments, and the review/PR record.

- **`src/` package layout.** Chosen to force install-before-import, which surfaces packaging mistakes (missing data files, wrong package config) during development instead of after publishing. Cost: a `pythonpath = ["."]` shim in the pytest config so the `tests` package is importable. *(Design spec.)*
- **`hatchling` build backend with a dynamic version read from `__init__.py`.** Picked for clean handling of the `py.typed` marker and the `migrations/` data files, and to keep `__version__` a single source of truth. *(Design spec.)*
- **`mypy --strict` + `django-stubs`, with a shipped `py.typed`.** The strict run is what makes the `py.typed` marker meaningful — without django-stubs, mypy can't see Django's types and "strict" would be hollow. The CI type-check runs against both the floor (Django 4.2) and ceiling (6.0) precisely because django-stubs is version-specific; that pairing has already caught a real annotation bug a single-version check missed (review follow-up, PR #4).
- **Stringly-typed storage (`str(value)` catch-all).** All values are stored and returned as strings; callers parse richer types on the read side. This keeps the column plain and DB-introspectable at the cost of pushing type recovery to the caller — a conscious trade toward operational transparency over API convenience. *(README, "Setting flags".)*
- **Missing-flag handling as a four-mode setting** (`return_false` default, `return_empty`, `return_none`, `exception`). The default returns `False` so a missing flag reads as "off"; the other modes serve callers who want `''`, `None`, or a hard error. The setting is validated both at startup and on the read path (see Invariants below).
  > Rationale for *exactly these four* modes — rather than, say, a caller-supplied default or a callable — is not recovered from project sources. The set is plausibly "the common falsy conventions plus an explicit failure," but no source states it.
- **Two-phase `set_from_json`** (validate the whole payload, then write inside one transaction). The validation pass runs entirely before `transaction.atomic()` so malformed input is rejected without ever touching the database — the common error case never half-writes, and rollback is reserved for a genuine mid-write DB failure. This guarantee was under-tested in early v1 and is now pinned by `test_late_db_failure_rolls_back_earlier_writes` (PR #4).
- **Pre-write name-length validation against `Flag.name.max_length` (255).** Enforced in application code, before the DB call, so an over-long name fails identically on every backend instead of truncating on SQLite and erroring on PostgreSQL (PR #1).
  > Rationale for the specific value **255** is not recovered — it is the conventional `CharField` bound and no source justifies a different number. It is mirrored in `_MAX_NAME_LENGTH` with a sync test so the two cannot drift.
- **No admin registration, no caching, no async support in v1.** All recorded as explicit non-goals for the 1.0.0 release. The empty admin module was removed entirely (a missing `admin.py` is silently fine in Django).

The point-in-time fresh-eyes review at [docs/reviews/review-20260621-191201.md](docs/reviews/review-20260621-191201.md) is the fullest single record of the v1 design's strengths and sharp edges; ongoing decisions are tracked in the project's GitHub issues rather than an in-repo log.

## Invariants, and why they hold

ARCHITECTURE.md enumerates the binding invariants with their "breaks:" clauses. The reasoning behind the two that are easiest to violate by accident:

- **Method-local model imports.** This holds only as long as no one hoists `from flagday.models import Flag` (or any other Django import) to module scope in `api.py`. It is tempting to do so for tidiness; the result is `AppRegistryNotReady` at startup for any project that has flagday in `INSTALLED_APPS` — which is every real project. The failure is at import time, loud, and total, so it is hard to ship by accident, but easy to introduce in a "cleanup" commit.
- **Single source for the valid mode set.** `_MISSING_SENTINELS` keys (plus `"exception"`) feed three consumers: the read-path dispatch, the error message listing valid modes, and the startup validator in `apps.ready()`. They hold together because all three read the same structure. Add a mode by editing only that dict and "exception"; add it in one place and forget another and the read path and the startup check will disagree about what is legal.

## Where the bodies are buried

- **`flag.set_from_json` (read) returns the method — looks like a leak, is intentional.** A reviewer's instinct is to "fix" it so reserved names raise on read too. That cannot be done without making `set_from_json` uncallable (see Core ideas §Reserved names). The behavior is correct; the README was the thing that was wrong about it, and it has been fixed.
- **`null=True` on a text field looks like the classic Django smell — leave it.** It is the mechanism behind the NULL/`''`/missing trichotomy. Normalizing it away would silently destroy the "cleared vs false vs never-set" distinction that adopters rely on.
- **The all-method-local imports look like cargo-culted laziness — they are deliberate.** Only `models` *must* be lazy for correctness; the rest are lazy to keep `import flagday` Django-free. This is documented in the `api.py` module docstring so it is not "tidied" into module-scope imports.
- **Adding a public method to `_FlagAccess` is a breaking change** even though nothing in the type system stops you. It silently reclassifies an existing flag name as a method. This is the highest-stakes trap in the codebase; the namespacing escape hatch is the intended path if the API must grow.
- **The reserved-name *read* path does no DB query for `_`-prefixed names, and that zero-query property is tested** (`django_assert_num_queries(0)`). It is not a micro-optimization — it is what stops Python's own attribute probes from hammering the database. Don't "simplify" the guard.

## Making common changes

- **Add or change a missing-flag mode.** Edit `_MISSING_SENTINELS` in `api.py` (for value-returning modes) and, if it is a non-value mode, the `"exception"`-style branch. The error message and the `ready()` startup validator derive from the same source, so they update for free. Add a test in `tests/test_api_read.py` covering the new mode, and one in `tests/test_apps.py` if startup validation should accept/reject it.
- **Change the Python→storage mapping.** Edit `_convert_for_storage`. It is shared by both `__setattr__` and `set_from_json`, so both the single-write and bulk paths change together — which is the point. Keep the identity (`is`) comparisons unless you intend to change how `0`/`1` are stored.
- **Add a new operation to the public surface.** Do **not** add a bare method to `_FlagAccess` (it reserves that flag name forever). Either add it as a module-level function in a new module, or introduce a namespaced sub-object on `flag`. Decide deliberately and document the choice.
- **Change the name length limit.** Update `_MAX_NAME_LENGTH` *and* `Flag.name.max_length` together, and generate the migration for the column change; `test_name_length_limit_matches_model` will fail if you change only one.
- **Add a field to `Flag`.** Edit `models.py`, run `makemigrations`, and review the new migration. If the field is another "value-like" column, decide its NULL/empty semantics consciously — the existing `value` column's behavior is a contract, not an accident.
