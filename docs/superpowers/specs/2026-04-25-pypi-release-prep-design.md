# flagday — PyPI release preparation (v1.0.0)

**Status:** Approved design (2026-04-25)
**Author:** Christophe Pettus <xof@thebuild.com>
**Goal:** Take the existing `flagday` Django app from a flat directory of source files into a fully packaged, tested, CI-covered, PyPI-publishable distribution at version `1.0.0`.

---

## 1. Context

`flagday` is a small Django reusable app providing attribute-style feature flags (`flag.<name>` to read, `flag.<name> = value` to write, plus `flag.set_from_json(...)` for bulk loads). The source today lives directly in `/Users/xof/Documents/Dev/flagday/` — i.e. the project root and the importable Python package are the same directory. There is no `pyproject.toml`, `README`, `LICENSE`, test suite, or CI configuration.

The newly-created upstream is `git@github.com:Xof/flagday.git`; no commits have been pushed yet, and the local directory is not yet a git repository.

The release target is `1.0.0` with `Development Status :: 5 - Production/Stable`. The author is committing to API stability, so the packaging needs to be correspondingly serious: types verified, tests run on every supported Python × Django combination, README complete enough to serve as the canonical reference.

## 2. Decisions

| # | Decision | Choice | Notes |
|---|---|---|---|
| 1 | Project layout | `src/` layout | Forces install-before-import, which catches packaging bugs early. |
| 2 | License | MIT | Holder: Christophe Pettus. |
| 3a | Python support | 3.10, 3.11, 3.12, 3.13 | Floor matches Django 5.x minimum. |
| 3b | Django support | 4.2 LTS, 5.1, 5.2, 6.0 | No upper bound on the install requirement; matrix excludes invalid intersections. |
| 4 | Build backend | `hatchling` | Clean handling of `py.typed` and `migrations/` data files. Single source of truth for `__version__`. |
| 5 | Tests | Real suite now | `pytest` + `pytest-django`, in-memory SQLite, ~40–50 tests covering documented behavior. |
| 6 | Repo URL | `https://github.com/Xof/flagday` | Used in `[project.urls]`. |
| 6b | CI | GitHub Actions, three jobs (lint / typecheck / test matrix) | Defined in `.github/workflows/ci.yml`. |
| 7 | README scope | "Standard" — complete API reference + quickstart | ~150–200 lines; renders as the PyPI long description. |
| 8 | Lint / typecheck | `ruff` + `mypy --strict` (with `django-stubs`) | Strict mypy is what makes the `py.typed` marker meaningful. |
| 9a | Author display | Christophe Pettus <xof@thebuild.com> | Not the email in the system context — explicitly overridden. |
| 9b | Version | `1.0.0` | Bumped from `0.1.0`. Source change in `src/flagday/__init__.py`. |
| 9c | Dev status classifier | `5 - Production/Stable` | Consistent with the 1.0.0 commitment. |
| 9d | One-line description | "Simple, opinionated feature flags for Django." | Used in `[project].description`. |
| 9e | Keywords | `django`, `feature-flags`, `flags`, `feature-toggle` | Used in `[project].keywords`. |
| §5 | Release workflow | **Manual for 1.0.0**; automated `release.yml` deferred | First release done by hand (`python -m build && twine upload`) so any rough edges surface before being baked into automation. |

## 3. Final project layout

```
flagday/                          ← project root + git repo
├── .github/
│   └── workflows/
│       └── ci.yml
├── .gitignore
├── LICENSE
├── README.md
├── CHANGELOG.md
├── pyproject.toml
├── docs/
│   └── superpowers/
│       └── specs/
│           └── 2026-04-25-pypi-release-prep-design.md   (this file)
├── src/
│   └── flagday/
│       ├── __init__.py           ← __version__ bumped to "1.0.0"
│       ├── admin.py
│       ├── api.py
│       ├── apps.py
│       ├── context_processors.py
│       ├── exceptions.py
│       ├── models.py
│       ├── py.typed
│       └── migrations/
│           ├── __init__.py
│           └── 0001_initial.py
└── tests/
    ├── conftest.py
    ├── settings.py
    ├── test_api_read.py
    ├── test_api_write.py
    ├── test_context_processor.py
    ├── test_set_from_json.py
    └── test_smoke.py
```

All current `.py` files move verbatim from the project root into `src/flagday/`. The package import path `from flagday.x import ...` is unchanged. `__pycache__/` and `.DS_Store` are removed and added to `.gitignore`.

## 4. `pyproject.toml`

```toml
[build-system]
requires = ["hatchling>=1.25"]
build-backend = "hatchling.build"

[project]
name = "flagday"
dynamic = ["version"]
description = "Simple, opinionated feature flags for Django."
readme = "README.md"
requires-python = ">=3.10"
license = "MIT"
license-files = ["LICENSE"]
authors = [{ name = "Christophe Pettus", email = "xof@thebuild.com" }]
keywords = ["django", "feature-flags", "flags", "feature-toggle"]
dependencies = ["Django>=4.2"]
classifiers = [
    "Development Status :: 5 - Production/Stable",
    "Environment :: Web Environment",
    "Framework :: Django",
    "Framework :: Django :: 4.2",
    "Framework :: Django :: 5.1",
    "Framework :: Django :: 5.2",
    "Framework :: Django :: 6.0",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Operating System :: OS Independent",
    "Programming Language :: Python",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Topic :: Software Development :: Libraries :: Python Modules",
    "Typing :: Typed",
]

[project.urls]
Homepage  = "https://github.com/Xof/flagday"
Source    = "https://github.com/Xof/flagday"
Issues    = "https://github.com/Xof/flagday/issues"
Changelog = "https://github.com/Xof/flagday/blob/main/CHANGELOG.md"

[project.optional-dependencies]
test = ["pytest>=8", "pytest-django>=4.9"]
dev  = ["flagday[test]", "ruff>=0.6", "mypy>=1.11", "django-stubs[compatible-mypy]>=5.1"]

[tool.hatch.version]
path = "src/flagday/__init__.py"

[tool.hatch.build.targets.wheel]
packages = ["src/flagday"]

[tool.hatch.build.targets.sdist]
include = ["src/flagday", "tests", "README.md", "LICENSE", "CHANGELOG.md", "pyproject.toml"]

[tool.ruff]
line-length = 100
target-version = "py310"
[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF"]

[tool.mypy]
python_version = "3.10"
strict = true
plugins = ["mypy_django_plugin.main"]

[tool.django-stubs]
django_settings_module = "tests.settings"

[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "tests.settings"
addopts = "-ra"
testpaths = ["tests"]
```

Notes:
- PEP 639 `license = "MIT"` + `license-files = ["LICENSE"]` is the modern declaration; the legacy `License :: OSI Approved :: MIT License` classifier is kept for one transition cycle.
- `Django>=4.2` has no upper bound; future Django releases are presumed compatible until proven otherwise. Reactive bumping is preferred over speculative pinning.
- `mypy --strict` plus `django-stubs` is what gives the shipped `py.typed` marker actual meaning. Without `django-stubs`, mypy can't see Django's types and the strict run is hollow.
- Version is dynamic and read by hatchling from `src/flagday/__init__.py` to avoid drift.

## 5. README

Scope: "Standard" (~150–200 lines). Section outline (titles and order are normative; prose may flex):

1. **`# flagday`** — title + one-sentence pitch.
2. **Badges** — PyPI version, supported Pythons, supported Djangos, CI status, License.
3. **Why flagday?** — short pitch: dynamic flags, DB-backed, no SaaS, deliberately stateless in v1 (callers wrap a cache themselves if they need one).
4. **Installation** — `pip install flagday`; add `"flagday"` to `INSTALLED_APPS`; run `manage.py migrate`.
5. **Quick start** — ~10 lines showing read, write, and missing-flag default.
6. **Reading flags** — `flag.<name>` semantics; tie `FLAGDAY_MISSING_FLAG_HANDLING` to its four modes here.
7. **Setting flags** — `flag.<name> = value`; type-conversion table:

   | Python value | Stored value |
   |---|---|
   | `False` | `""` |
   | `True` | `"True"` |
   | `None` | `NULL` |
   | anything else | `str(value)` |

   Plus the note that reads return strings (and adopters parse on the read side).
8. **Bulk loading from JSON** — `flag.set_from_json(blob)`; accepts an object or a list of objects; atomic.
9. **Configuration** — `FLAGDAY_MISSING_FLAG_HANDLING` reference table.
10. **Templates** — `flagday.context_processors.flag` recipe with example `{% if flag.maintenance_mode %}` block.
11. **Reserved names** — why `_foo` and `set_from_json` (and other class methods) are rejected as flag names.
12. **Exceptions** — `FlagdayException`, `FlagdayNoSuchFlagException`, `FlagdayInvalidJSONException`.
13. **Versioning & compatibility** — SemVer; supported Django and Python ranges.
14. **Development** — `pip install -e .[dev]`; `pytest`; `ruff check`; `mypy src tests`.
15. **License** — MIT.

Explicitly excluded from v1: `CONTRIBUTING.md`, code-of-conduct, design-rationale prose (already in source docstrings).

## 6. Test suite

Stack: `pytest` + `pytest-django`; in-memory SQLite; one settings module; one `conftest.py`.

### `tests/settings.py`

```python
SECRET_KEY = "flagday-test"
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
INSTALLED_APPS = ["django.contrib.contenttypes", "django.contrib.auth", "flagday"]
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
```

(`contenttypes` + `auth` are not strictly required by flagday but are cheap and avoid surprises if a future test references the user model.)

### `tests/conftest.py`

`@pytest.fixture(autouse=True)` enabling the `db` fixture, so each test gets a clean transactional DB without per-function decoration.

### Test files

| File | What it asserts |
|---|---|
| `test_smoke.py` | `import flagday`; `flagday.__version__ == "1.0.0"`; `flagday.Flag` resolves via PEP 562 `__getattr__`; deferred-import pattern doesn't error. |
| `test_api_read.py` | All four `FLAGDAY_MISSING_FLAG_HANDLING` modes (`return_false`, `return_empty`, `return_none`, `exception`) plus an invalid mode raising `ImproperlyConfigured`. Existing flag returns its stored string. Underscore-name access on `flag` raises `AttributeError` *without* hitting the DB (locked down with `django_assert_num_queries(0)`). |
| `test_api_write.py` | `flag.x = True` → `"True"`; `flag.x = False` → `""`; `flag.x = None` → `NULL`; `flag.x = 0` → `"0"` (the `is`-vs-`==` subtlety); `flag.x = "hello"` → `"hello"`; second assignment to same name updates rather than duplicates; assigning to a reserved name (`_foo`, `set_from_json`) raises `AttributeError`. |
| `test_set_from_json.py` | Happy paths: single object, list of objects, mixed scalar value types. Atomicity: an invalid late element rolls back earlier writes (verified via `Flag.objects.count()`). Error paths exercising every branch in `set_from_json`: non-str/bytes input, malformed JSON, top-level scalar, list with non-object element, non-string key, reserved key, non-scalar value, nested object value. Each error path asserts both exception type and a substring of the message. |
| `test_context_processor.py` | `flagday.context_processors.flag(request)` returns `{"flag": <singleton>}`; rendering a template using `{% if flag.foo %}` against a real flag works end-to-end. |

Total: ~40–50 small, fast tests; well under one second runtime.

## 7. CI workflow (`.github/workflows/ci.yml`)

Triggers: `push` to `main`, every `pull_request`.

### Job 1 — `lint` (one runner)
- Python 3.13.
- `pip install -e ".[dev]"`.
- `ruff check .` then `ruff format --check .`.

### Job 2 — `typecheck` (one runner)
- Python 3.13.
- `pip install -e ".[dev]"`.
- `mypy src tests`.

### Job 3 — `test` (matrix)
- `runs-on: ubuntu-latest`.
- `fail-fast: false`.
- Matrix:
  - `python: ["3.10", "3.11", "3.12", "3.13"]`
  - `django: ["4.2", "5.1", "5.2", "6.0"]`
  - Excludes:
    - `{python: "3.10", django: "6.0"}` (Django 6.0 needs Python ≥ 3.12)
    - `{python: "3.11", django: "6.0"}` (same)
    - `{python: "3.13", django: "4.2"}` (Django 4.2 supports up to 3.12)
- Steps: checkout → setup-python (with pip cache) → `pip install -e ".[test]" "Django~=${{ matrix.django }}.0"` → `pytest`.

That yields 13 active matrix cells out of 16 (3 excluded).

### Out of scope for v1
- Coverage upload (Codecov) — adds an external dependency and a token.
- Pre-commit hooks — local-developer concern; CI lint job is canonical.
- Release / publish workflow — first 1.0.0 release is manual.

## 8. Other files

- **`LICENSE`** — verbatim MIT license text, "Copyright (c) 2026 Christophe Pettus".
- **`CHANGELOG.md`** — keep-a-changelog format, seeded with a `## [1.0.0] — 2026-04-25` entry summarizing what's in the release ("Initial public release. Django 4.2 / 5.1 / 5.2 / 6.0; Python 3.10–3.13.").
- **`.gitignore`** — Python defaults (`__pycache__/`, `*.py[cod]`, `*.egg-info/`, `build/`, `dist/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `.coverage`, `htmlcov/`, `.venv/`, `venv/`, `*.sqlite3`) plus macOS noise (`.DS_Store`).

## 9. Source-code changes

The only edit to existing source is in `src/flagday/__init__.py`:

```python
__version__ = "1.0.0"   # was "0.1.0"
```

No other behavioral change. All other files move verbatim.

## 10. Out of scope (explicit)

- Refactors of the existing API or model.
- Adding caching, async support, or new flag types.
- Web admin customisation beyond what `admin.py` already (doesn't) do.
- Pre-commit hooks, coverage uploads, automated release publishing.
- Migration-squashing or any model schema change.

## 11. Acceptance criteria

The release is "ready" when, on a clean checkout of the new layout:

1. `pip install -e ".[dev]"` succeeds on Python 3.10–3.13.
2. `ruff check .` and `ruff format --check .` pass.
3. `mypy src tests` passes under `--strict`.
4. `pytest` passes with all ~40–50 tests.
5. `python -m build` produces a wheel and sdist; the wheel contains `src/flagday/py.typed` and `src/flagday/migrations/0001_initial.py`.
6. `twine check dist/*` reports no issues.
7. `pip install dist/flagday-1.0.0-py3-none-any.whl` into a fresh venv with a minimal Django project lets `from flagday import flag` succeed and `python manage.py migrate` create the table.
8. CI passes on all 13 matrix cells plus lint and typecheck jobs.
9. README renders correctly on PyPI's preview (no broken markup).
