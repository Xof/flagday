# flagday — Issues

Working tracker for findings from the fresh-eyes code review and its follow-ups.
Full point-in-time analysis: [docs/reviews/review-20260621-191201.md](docs/reviews/review-20260621-191201.md).

Sources: a fresh-eyes correctness/design review (the link above) and a ponytail
over-engineering audit (complexity lens — what to delete/shrink). Where both
passes flagged the same thing it's a single entry, cross-referenced as such.

Severity legend (from the review): **BUG** (wrong behavior) · **DESIGN**
(architecture / contract) · **SMELL** (works, but invites trouble) · **NIT**
(cosmetic). No open **BUG**s were ever found; as of #4, every finding below —
through the nits — has been resolved.

## Summary

| ID | Sev | Area | Title | Status |
|----|-----|------|-------|--------|
| FD-01 | SMELL | tests | `set_from_json` atomic-rollback guarantee is untested | Resolved (#4) |
| FD-02 | SMELL | docs | `admin.py` ships a stale "will be populated" docstring | Resolved (#4) |
| FD-03 | DESIGN | config | Invalid `FLAGDAY_MISSING_FLAG_HANDLING` validated lazily, never at startup | Resolved (#4) |
| FD-04 | DESIGN | api | Reserved-name rule is a forward-compat hazard for new methods | Resolved (#4) |
| FD-05 | SMELL | api | Valid missing-modes encoded twice (constant + `if/elif`) | Resolved (#4) |
| FD-06 | SMELL | ci | `typecheck` runs `mypy` only against newest Django | Resolved (#4) |
| FD-07 | DESIGN | ci | No dependency-audit step (`pip-audit` / `safety`) | Resolved (#4) |
| FD-08 | NIT | code | Unreachable `isinstance(key, str)` branch in `set_from_json` | Resolved (#4) |
| FD-09 | NIT | packaging | `uv.lock` is an untracked, un-ignored stray | Resolved (#4) |
| FD-10 | NIT | api | `FlagdayInvalidJSONException` carries no structured payload | Resolved (#4) |
| FD-11 | NIT | docs | README claims Python 3.10–3.13 while `requires-python` has no upper bound | Resolved (#4) |
| FD-12 | NIT | async | Blocking ORM read would stall an `async def` view | Resolved (#4) |
| FD-13 | NIT | docs | Superseded one-shot release-prep planning docs (~1.8k lines) | Resolved (#4) |
| FD-14 | NIT | tests | Speculative `contenttypes` + `auth` in test `INSTALLED_APPS` | Resolved (#4) |
| R-01 | — | docs | "Reading flags" misdescribed reserved-name reads | **Resolved** (#1) |
| R-02 | — | api | Flag-name length was unvalidated | **Resolved** (#1) |
| R-03 | — | imports | All-method-local imports looked accidental | **Resolved** (#1, documented) |
| R-04 | — | ci | CI green-state unverified | **Resolved** (verified) |

---

## Finding details

All resolved in #4 — see the **Resolution log** under [Resolved](#resolved) for
what changed per item. Entries are kept below for the rationale.

### FD-01 · SMELL · `set_from_json` atomic-rollback guarantee is untested
- **Where:** `src/flagday/api.py` → `_FlagAccess.set_from_json` (the
  `transaction.atomic()` block); `tests/test_set_from_json.py`.
- **What / why:** All input validation runs *before* `transaction.atomic()`, so
  the only way to reach the rollback path is a DB-level failure mid-loop. The
  README's headline promise — "upserts every key inside a single transaction (so
  a late failure rolls back earlier writes)" — therefore has no test that
  actually triggers a mid-transaction failure. `test_validation_failure_writes_nothing`
  even concedes it exercises validate-first, not the atomic block. SQLite (the
  test backend) won't produce a natural error here because it doesn't enforce
  `CharField(255)`.
- **Direction:** Add a test that monkeypatches `Flag.objects.update_or_create`
  to raise on the second call and asserts the first key did not persist.

### FD-02 · SMELL · `admin.py` ships a stale "will be populated" docstring
- **Where:** `src/flagday/admin.py`.
- **What / why:** The file is a single docstring — "Populated when the model
  design lands." The model has landed (this is 1.0.0 `Production/Stable`). The
  design spec (§10) records "no admin customisation" as a *deliberate* v1
  decision, so the missing registration isn't the problem; the comment reads as
  a forgotten TODO instead of a decision.
- **Direction:** Delete the file outright — Django silently skips a missing
  `admin.py`, so it buys nothing — or, if kept, replace the docstring with the
  actual decision ("Intentionally empty: `Flag` is not registered in the admin
  in v1; manage flags via the API/shell"). The over-engineering audit favors
  deletion (`delete`).

### FD-03 · DESIGN · Invalid `FLAGDAY_MISSING_FLAG_HANDLING` validated lazily
- **Where:** `src/flagday/api.py` → `_FlagAccess.__getattr__`.
- **What / why:** An invalid mode string only raises `ImproperlyConfigured` when
  a *missing* flag is read under the fall-through branch — and never at all under
  the default mode or when flags happen to exist. A typo can sit undetected
  indefinitely. (This lazy behavior is documented in the README, so it's a
  conscious tradeoff, not a bug — but fail-late is arguably the wrong default for
  a misconfiguration.)
- **Direction:** Optional fast-fail validation in `FlagdayConfig.ready()` that
  checks the setting (if present) against `_VALID_MISSING_MODES` at startup.

### FD-04 · DESIGN · Reserved-name rule is a forward-compat hazard
- **Where:** `src/flagday/api.py` → `_FlagAccess`.
- **What / why:** The reserved-name contract is asymmetric: writes/JSON-keys are
  rejected for any name that resolves on `type(flag)`, but reads can't be
  (Python resolves the real method first). The deeper consequence is forward
  compatibility — **adding any public method to `_FlagAccess` in a future
  version retroactively shadows any existing flag of that name** (its reads start
  returning the method; its writes start raising).
- **Direction:** Treat "add a public method to the singleton" as a breaking
  change; note it in the docs. If the method surface ever needs to grow,
  consider namespacing methods off the flag-name space (e.g. a sub-object like
  `flag.bulk.set_from_json(...)`).

### FD-05 · SMELL · Valid missing-modes encoded twice
- **Where:** `src/flagday/api.py` → `_VALID_MISSING_MODES` vs the `if/elif`
  dispatch in `__getattr__`.
- **What / why:** The set of valid modes lives in two places; adding a mode means
  editing both, and they can drift (the tuple is only used for the error
  message).
- **Direction:** Drive the non-exception modes from a single dict
  (`{"return_false": False, "return_empty": "", "return_none": None}`),
  special-case `"exception"`, and derive the error-message set from that dict
  plus `"exception"`.
- **Also flagged by:** the over-engineering audit, as a `shrink` (same fix; nets
  ~4 lines and removes the duplicated constant).

### FD-06 · SMELL · `typecheck` runs `mypy` only against newest Django
- **Where:** `.github/workflows/ci.yml` → `typecheck` job.
- **What / why:** The job installs `.[dev]` (latest Django) and type-checks once.
  `django-stubs` is version-specific, so a type issue that only manifests under
  the 4.2 stubs would go uncaught despite 4.2 being a supported, classifier-
  claimed runtime. Low risk given how small the code is.
- **Direction:** Optionally run `mypy` against the floor Django too, or document
  that typecheck intentionally tracks latest only.

### FD-07 · DESIGN · No dependency-audit step in CI
- **Where:** `.github/workflows/ci.yml`.
- **What / why:** No `pip-audit` / `safety` step. The standard "shipped library"
  CI baseline includes a dependency audit. Low practical value here (one runtime
  dependency, Django), but it's the one missing baseline piece.
- **Direction:** Add a non-gating `pip-audit` job, or record the decision to
  skip it.

### FD-08 · NIT · Unreachable `isinstance(key, str)` branch
- **Where:** `src/flagday/api.py` → `set_from_json` key loop.
- **What / why:** `json.loads` (no custom hooks) always yields `str` keys for
  JSON objects, so `if not isinstance(key, str): raise ...` can never fire and
  has no test (none is constructible). Dead defensive code at a boundary that
  isn't one.
- **Direction:** Drop it, or comment that it guards a future `object_pairs_hook`.
- **Also flagged by:** the over-engineering audit, as a `delete`.

### FD-09 · NIT · `uv.lock` is an untracked, un-ignored stray
- **Where:** repo root.
- **What / why:** The project builds with `hatchling` and CI installs with
  `pip`; `uv.lock` is a leftover from an ad-hoc `uv` run, neither tracked nor in
  `.gitignore`.
- **Direction:** Adopt it (commit + use in CI) or add `uv.lock` to `.gitignore`.

### FD-10 · NIT · `FlagdayInvalidJSONException` carries no structured payload
- **Where:** `src/flagday/exceptions.py`.
- **What / why:** Its sibling `FlagdayNoSuchFlagException` exposes `.flag_name`,
  but `FlagdayInvalidJSONException` forces callers to parse the message string to
  learn which key/index was invalid.
- **Direction:** If `set_from_json` grows, attach the offending key/index as an
  attribute.

### FD-11 · NIT · README Python range vs `requires-python`
- **Where:** `README.md` (*Versioning & compatibility*) vs `pyproject.toml`
  (`requires-python = ">=3.10"`).
- **What / why:** README lists Python 3.10–3.13; the install requirement has no
  upper bound, so 3.14+ installs are permitted but untested/unclassified.
  Conventional and fine.
- **Direction:** Leave as-is, or add an explicit cap if you want install-time
  enforcement.

### FD-12 · NIT · Blocking ORM read in an async context
- **Where:** `src/flagday/api.py` → `_FlagAccess.__getattr__`.
- **What / why:** Every read is a blocking ORM `get()`. Calling `flag.x` from
  inside an `async def` view would block the event loop. Out of scope for v1
  (the README markets statelessness, not async).
- **Direction:** A one-line docs note if async support is ever considered.

### FD-13 · NIT · Superseded release-prep planning docs (~1.8k lines)
- **Where:** `docs/superpowers/plans/2026-04-25-pypi-release-prep.md`,
  `docs/superpowers/specs/2026-04-25-pypi-release-prep-design.md`.
- **What / why:** 1,815 lines of one-shot release-prep planning — 6× the 288
  lines of source. Their content is fully superseded by the shipped README and
  CHANGELOG. Pure housekeeping, not complexity; the only reason to keep them is
  provenance. (Surfaced by the over-engineering audit as the single biggest
  deletable chunk in the tree.)
- **Direction:** Delete if you don't want them as history; otherwise leave. No
  code impact either way.

### FD-14 · NIT · Speculative `contenttypes` + `auth` in test settings
- **Where:** `tests/settings.py` → `INSTALLED_APPS`.
- **What / why:** `INSTALLED_APPS` carries `django.contrib.contenttypes` and
  `django.contrib.auth`, which flagday does not use — the settings docstring
  itself admits they're there "if a future test grows." Classic YAGNI: their
  migrations run on every test-DB setup for no current benefit. (Over-engineering
  audit: `yagni`.)
- **Direction:** Reduce to `["flagday"]`; add a contrib app back when a test
  actually needs one.

---

## Resolved

### Resolution log (#4) — FD-01…FD-14

- **FD-01** — added `test_late_db_failure_rolls_back_earlier_writes`: patches
  `update_or_create` to fail on the second write and asserts the first is rolled
  back, so the atomic guarantee is now actually exercised.
- **FD-02** — deleted `src/flagday/admin.py` (Django silently skips a missing
  admin module).
- **FD-03** — `FlagdayConfig.ready()` now validates `FLAGDAY_MISSING_FLAG_HANDLING`
  at startup; covered by `tests/test_apps.py`.
- **FD-04** — documented the forward-compat invariant on `_FlagAccess` (adding a
  public method is a breaking change; namespace future methods off the flag space).
- **FD-05** — replaced the four-arm `if/elif` mode dispatch and its duplicate
  constant with a single `_MISSING_SENTINELS` dict; `_VALID_MISSING_MODES` is now
  derived from it.
- **FD-06** — `typecheck` now runs against floor (4.2 / py3.12) and ceiling
  (6.0 / py3.13). The floor cell immediately caught a real `object`-vs-`str | None`
  annotation bug in `set_from_json`, which this PR also fixes.
- **FD-07** — added a report-only (`continue-on-error`) `pip-audit` CI job.
- **FD-08** — removed the unreachable `isinstance(key, str)` branch in
  `set_from_json`.
- **FD-09** — added `uv.lock` to `.gitignore`.
- **FD-10** — documented `FlagdayInvalidJSONException` as intentionally
  message-only (no speculative structured payload).
- **FD-11** — README now notes both `requires-python` and `Django` are open-ended,
  with the listed versions being the CI-exercised set.
- **FD-12** — README notes reads are blocking and how to call them from an `async`
  view.
- **FD-13** — deleted the ~1.8k lines of superseded release-prep planning docs.
- **FD-14** — trimmed the test `INSTALLED_APPS` to `["flagday"]`.

### R-01 · "Reading flags" misdescribed reserved-name reads — Resolved (#1)
The README claimed reading a method-named flag (`flag.set_from_json`) raised
`AttributeError` without a DB hit. In reality the read resolves to the bound
method — required for the documented `flag.set_from_json(...)` bulk-load to be
callable. Resolved by correcting the *Reading flags* section and pinning the
real behavior with `test_reading_method_name_returns_the_method_not_a_flag`
(asserts callable, zero queries). The reserved-name `AttributeError` rejection
applies to writes and `set_from_json` keys, not reads.

### R-02 · Flag-name length was unvalidated — Resolved (#1)
A name longer than the `Flag.name` column (255) silently truncated on SQLite and
errored at the DB layer on PostgreSQL. Now checked before any DB touch:
`flag.<name> = ...` raises `ValueError`; a `flag.set_from_json(...)` key raises
`FlagdayInvalidJSONException`. Limit held in `_MAX_NAME_LENGTH`, pinned to
`Flag.name.max_length` by `test_name_length_limit_matches_model` so the two
can't drift. Documented in both README write sections and the CHANGELOG.

### R-03 · All-method-local imports looked accidental — Resolved (#1, documented)
Confirmed deliberate: keeping *every* import method-local (not just the
registry-sensitive `flagday.models` one) keeps `import flagday` free of Django
side effects until a flag is touched. Documented as an intentional invariant in
the `api.py` module docstring rather than changed.

### R-04 · CI green-state unverified — Resolved (verified)
Confirmed the latest `main` run is at the reviewed commit and
`completed / success` (lint, typecheck, and the 13-cell matrix). The full suite
also passes locally on the top cell (Python 3.13 / Django 6.0.4).
