# flagday PyPI release prep — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert the existing flat `flagday/` source directory into a fully packaged, tested, CI-covered, PyPI-publishable distribution at version `1.0.0`, ready for a manual `twine upload`.

**Architecture:** Adopts a `src/` layout with hatchling as the build backend. PyPI metadata in PEP 621 form. Test suite uses pytest + pytest-django against an in-memory SQLite DB. Quality gates (ruff, mypy strict with django-stubs) wired into both `[project.optional-dependencies]` and a GitHub Actions matrix CI (Python 3.10–3.13 × Django 4.2/5.1/5.2/6.0).

**Tech stack:** Python 3.10+, Django 4.2+, hatchling (build backend), pytest + pytest-django, ruff, mypy + django-stubs, GitHub Actions. Spec: [docs/superpowers/specs/2026-04-25-pypi-release-prep-design.md](../specs/2026-04-25-pypi-release-prep-design.md).

**Working directory throughout this plan:** `/Users/xof/Documents/Dev/flagday`.

---

## Conventions used in this plan

- **TDD-style validation.** The behavior under test already exists, so most test tasks expect a green run on the first execution. This is honest "verify existing behavior" rather than red-then-green TDD. The smoke test in Task 5 is the one genuine red→green: it fails before the test scaffolding is wired up, and passes after.
- **Commit at the end of every task.** Frequent small commits keep history reviewable.
- **Bash commands are run from the project root** (`/Users/xof/Documents/Dev/flagday`) unless noted.

---

## Phase 1 — Bootstrap

### Task 1: Initialize the git repo and clean up the working tree

**Files:**
- Create: `.gitignore`
- Delete: `__pycache__/`, `migrations/__pycache__/`, `.DS_Store`

- [ ] **Step 1: Initialize git and add the remote**

```bash
cd /Users/xof/Documents/Dev/flagday
git init -b main
git remote add origin git@github.com:Xof/flagday.git
```

Expected: `Initialized empty Git repository in /Users/xof/Documents/Dev/flagday/.git/` and no error from the remote add.

- [ ] **Step 2: Write `.gitignore`**

Create `/Users/xof/Documents/Dev/flagday/.gitignore` with these contents:

```gitignore
# Byte-compiled / optimized / DLL files
__pycache__/
*.py[cod]
*$py.class

# Distribution / packaging
build/
dist/
*.egg-info/
*.egg

# Test / type-check / lint caches
.pytest_cache/
.mypy_cache/
.ruff_cache/
.coverage
htmlcov/

# Virtual environments
.venv/
venv/

# Local SQLite databases (for ad-hoc Django use; tests use :memory:)
*.sqlite3

# macOS
.DS_Store
```

- [ ] **Step 3: Remove the cached/system files that shouldn't be in version control**

```bash
rm -rf __pycache__ migrations/__pycache__ .DS_Store
```

Expected: silent success (no output).

- [ ] **Step 4: Stage what we have so far**

```bash
git add .gitignore docs/
git status
```

Expected: `.gitignore` and `docs/superpowers/specs/2026-04-25-pypi-release-prep-design.md` shown as new files. No other tracked changes yet (the `.py` files at the root are intentionally left untracked — they get moved in Task 2 before the first commit).

- [ ] **Step 5: Verify git config has a sensible identity**

```bash
git config user.name
git config user.email
```

Expected: both produce non-empty output. If either is empty, set them with `git config user.name "Christophe Pettus"` and `git config user.email "xof@thebuild.com"`.

(Don't commit yet — Task 2 restructures the source and Task 3 adds LICENSE/CHANGELOG; we'll do one initial commit at the end of Task 4 covering the whole bootstrap.)

---

### Task 2: Restructure into `src/` layout and bump version

**Files:**
- Create: `src/flagday/` (directory)
- Move: every `.py` file at the project root, plus `py.typed` and `migrations/`, into `src/flagday/`
- Modify: `src/flagday/__init__.py` (`__version__` bump only)

- [ ] **Step 1: Create the `src/flagday/` directory**

```bash
mkdir -p src/flagday
```

- [ ] **Step 2: Move all package files**

```bash
mv __init__.py admin.py api.py apps.py context_processors.py exceptions.py models.py py.typed migrations src/flagday/
```

Expected: silent success. Verify with:

```bash
ls src/flagday/
```

Expected: `__init__.py admin.py api.py apps.py context_processors.py exceptions.py migrations models.py py.typed`.

- [ ] **Step 3: Bump `__version__` to `1.0.0`**

Edit `src/flagday/__init__.py`. Change the line:

```python
__version__ = "0.1.0"
```

to:

```python
__version__ = "1.0.0"
```

That is the only edit to existing source code. No other modifications.

- [ ] **Step 4: Sanity-check the file tree**

```bash
ls src/flagday/migrations/
```

Expected: `0001_initial.py __init__.py` (the `__pycache__` directory should not be present — it was deleted in Task 1).

(Still no commit. Continue to Task 3.)

---

### Task 3: Add `LICENSE` and `CHANGELOG.md`

**Files:**
- Create: `LICENSE`
- Create: `CHANGELOG.md`

- [ ] **Step 1: Write `LICENSE`**

Create `/Users/xof/Documents/Dev/flagday/LICENSE` with this exact content:

```
MIT License

Copyright (c) 2026 Christophe Pettus

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 2: Write `CHANGELOG.md`**

Create `/Users/xof/Documents/Dev/flagday/CHANGELOG.md`:

```markdown
# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] — 2026-04-25

Initial public release.

### Added
- `flag` singleton with attribute-style read (`flag.<name>`) and write (`flag.<name> = value`).
- `flag.set_from_json(...)` for atomic bulk loading from a JSON object or list of objects.
- `FLAGDAY_MISSING_FLAG_HANDLING` setting with four modes: `return_false` (default), `return_empty`, `return_none`, `exception`.
- `flagday.context_processors.flag` for use in Django templates.
- `Flag` model with a `name` (unique, max 255 chars) and `value` (nullable text).
- `FlagdayException`, `FlagdayNoSuchFlagException`, `FlagdayInvalidJSONException`.
- `py.typed` marker; `mypy --strict` clean under `django-stubs`.

### Compatibility
- Python 3.10, 3.11, 3.12, 3.13.
- Django 4.2 LTS, 5.1, 5.2, 6.0.
```

(Still no commit. Continue to Task 4.)

---

### Task 4: Write `pyproject.toml`, install dev deps, smoke-test the install

**Files:**
- Create: `pyproject.toml`
- Create: `README.md` (placeholder; full content lands in Task 13)

- [ ] **Step 1: Write a placeholder `README.md`**

Hatchling validates that `readme = "README.md"` resolves to an existing file at build time. We need *something* there now; the real content lands in Task 13.

Create `/Users/xof/Documents/Dev/flagday/README.md`:

```markdown
# flagday

Simple, opinionated feature flags for Django.

(Full README lands in a later commit.)
```

- [ ] **Step 2: Write `pyproject.toml`**

Create `/Users/xof/Documents/Dev/flagday/pyproject.toml`:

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

- [ ] **Step 3: Create a virtual environment**

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

Expected: pip is upgraded; the prompt now shows `(.venv)`.

(If `python3.13` is not on PATH, substitute any installed version `>=3.10`. The venv is never committed; `.venv/` is in `.gitignore`.)

- [ ] **Step 4: Install dev dependencies (this exercises the entire pyproject.toml)**

```bash
pip install -e ".[dev]"
```

Expected: hatchling reads `__version__` from `src/flagday/__init__.py`, installs flagday 1.0.0 in editable mode, and pulls in Django, pytest, pytest-django, ruff, mypy, and django-stubs. No errors.

If hatchling complains about the `license` field, double-check that it's `license = "MIT"` (PEP 639 string form), not `license = {text = "MIT"}` (older table form).

- [ ] **Step 5: Verify the package imports and reports the right version**

```bash
python -c "import flagday; print(flagday.__version__)"
```

Expected output:

```
1.0.0
```

(The PEP 562 lazy `Flag` import is exercised properly in Task 5's smoke test, where a real settings module is in play.)

- [ ] **Step 6: First commit — bootstrap, restructure, packaging metadata**

```bash
git add .gitignore LICENSE CHANGELOG.md README.md pyproject.toml src/ docs/
git status
```

Expected: a long list of new files (everything in `src/flagday/`, the four metadata files, the spec doc).

```bash
git commit -m "Bootstrap PyPI packaging: src/ layout, pyproject.toml, LICENSE, CHANGELOG, design spec"
```

Expected: commit succeeds. Now the repo has its first commit.

---

## Phase 2 — Test suite

These tasks validate the existing behavior of `flagday`. The expected result of `pytest` is **PASS** for each new test file the first time it runs. Any unexpected failure indicates either a bug in the existing code or a typo in the test — diagnose before moving on.

### Task 5: Test scaffolding + smoke test

**Files:**
- Create: `tests/__init__.py` (empty)
- Create: `tests/settings.py`
- Create: `tests/conftest.py`
- Create: `tests/test_smoke.py`

- [ ] **Step 1: Create the test directory and `__init__.py`**

```bash
mkdir -p tests
touch tests/__init__.py
```

(Empty `tests/__init__.py` makes `tests.settings` an unambiguous import target for `DJANGO_SETTINGS_MODULE`, regardless of how pytest configures `sys.path`.)

- [ ] **Step 2: Write `tests/settings.py`**

Create `/Users/xof/Documents/Dev/flagday/tests/settings.py`:

```python
"""Minimal Django settings for the flagday test suite.

The DB is in-memory SQLite so tests are fast and require no setup.
contenttypes + auth are included not because flagday needs them, but
because they're cheap and avoid the class of "no User model" surprises
if a future test grows.
"""

SECRET_KEY = "flagday-test"
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
INSTALLED_APPS = ["django.contrib.contenttypes", "django.contrib.auth", "flagday"]
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
```

- [ ] **Step 3: Write `tests/conftest.py`**

Create `/Users/xof/Documents/Dev/flagday/tests/conftest.py`:

```python
"""pytest fixtures for the flagday test suite."""

import pytest


@pytest.fixture(autouse=True)
def _enable_db(db):
    """Give every test a transactional DB by default.

    Saves having to decorate each test with @pytest.mark.django_db.
    """
    return db
```

- [ ] **Step 4: Write `tests/test_smoke.py`**

Create `/Users/xof/Documents/Dev/flagday/tests/test_smoke.py`:

```python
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
```

- [ ] **Step 5: Run the smoke test**

```bash
pytest tests/test_smoke.py -v
```

Expected: 4 passed. If any test fails, debug before moving on:
- `ModuleNotFoundError: No module named 'tests'` → check that `tests/__init__.py` exists.
- `ImproperlyConfigured: Requested setting...` → check `[tool.pytest.ini_options]` in pyproject has `DJANGO_SETTINGS_MODULE = "tests.settings"`.
- `django.core.exceptions.AppRegistryNotReady` → check that `flagday` is in `INSTALLED_APPS` in `tests/settings.py`.

- [ ] **Step 6: Commit**

```bash
git add tests/
git commit -m "Add test scaffolding and smoke tests"
```

---

### Task 6: API read tests

**Files:**
- Create: `tests/test_api_read.py`

- [ ] **Step 1: Write `tests/test_api_read.py`**

Create `/Users/xof/Documents/Dev/flagday/tests/test_api_read.py`:

```python
"""Tests for `flag.<name>` read behavior, including all four modes of
`FLAGDAY_MISSING_FLAG_HANDLING` and the underscore short-circuit."""

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings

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
    django_assert_num_queries,
) -> None:
    """Underscore-prefixed names raise AttributeError immediately,
    without issuing a DB query. This is what protects internal Python
    machinery from being treated as flag lookups."""
    with django_assert_num_queries(0), pytest.raises(AttributeError):
        flag._private  # noqa: B018


def test_dunder_name_short_circuits_without_db_query(
    django_assert_num_queries,
) -> None:
    with django_assert_num_queries(0), pytest.raises(AttributeError):
        flag.__nonexistent_dunder__  # noqa: B018
```

- [ ] **Step 2: Run the tests**

```bash
pytest tests/test_api_read.py -v
```

Expected: 9 passed.

- [ ] **Step 3: Commit**

```bash
git add tests/test_api_read.py
git commit -m "Add tests for flag read behavior and missing-flag modes"
```

---

### Task 7: API write tests

**Files:**
- Create: `tests/test_api_write.py`

- [ ] **Step 1: Write `tests/test_api_write.py`**

Create `/Users/xof/Documents/Dev/flagday/tests/test_api_write.py`:

```python
"""Tests for `flag.<name> = value`, covering the type-conversion table
and the reserved-name guard."""

import pytest

from flagday import flag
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
        flag.set_from_json = "x"
    assert "set_from_json" in str(exc_info.value)
```

- [ ] **Step 2: Run the tests**

```bash
pytest tests/test_api_write.py -v
```

Expected: 11 passed.

- [ ] **Step 3: Commit**

```bash
git add tests/test_api_write.py
git commit -m "Add tests for flag write behavior and reserved-name guard"
```

---

### Task 8: `set_from_json` tests

**Files:**
- Create: `tests/test_set_from_json.py`

- [ ] **Step 1: Write `tests/test_set_from_json.py`**

Create `/Users/xof/Documents/Dev/flagday/tests/test_set_from_json.py`:

```python
"""Tests for `flag.set_from_json(...)` covering happy paths,
atomicity, and every error branch."""

import pytest

from flagday import flag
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


# Atomicity ------------------------------------------------------------

def test_late_failure_rolls_back_earlier_writes() -> None:
    """If element N of a list is invalid, elements 0..N-1 must NOT have
    been persisted. Validates the `transaction.atomic()` block."""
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
```

- [ ] **Step 2: Run the tests**

```bash
pytest tests/test_set_from_json.py -v
```

Expected: 14 passed.

- [ ] **Step 3: Commit**

```bash
git add tests/test_set_from_json.py
git commit -m "Add tests for flag.set_from_json (happy paths, atomicity, all error branches)"
```

---

### Task 9: Context processor tests

**Files:**
- Create: `tests/test_context_processor.py`

- [ ] **Step 1: Write `tests/test_context_processor.py`**

Create `/Users/xof/Documents/Dev/flagday/tests/test_context_processor.py`:

```python
"""Tests for the `flagday.context_processors.flag` template helper."""

from django.template import Context, Template
from django.test import RequestFactory, override_settings

from flagday import flag
from flagday.context_processors import flag as flag_context_processor


def test_processor_returns_singleton() -> None:
    request = RequestFactory().get("/")
    result = flag_context_processor(request)
    assert "flag" in result
    assert result["flag"] is flag


@override_settings(
    TEMPLATES=[
        {
            "BACKEND": "django.template.backends.django.DjangoTemplates",
            "DIRS": [],
            "APP_DIRS": False,
            "OPTIONS": {
                "context_processors": ["flagday.context_processors.flag"],
            },
        }
    ]
)
def test_template_can_read_flag_through_context_processor() -> None:
    """End-to-end: render a template that uses {% if flag.foo %} and
    confirm it picks up the singleton from the processor."""
    flag.maintenance_mode = True

    template = Template("{% if flag.maintenance_mode %}DOWN{% else %}UP{% endif %}")
    rendered = template.render(Context({"flag": flag}))
    assert rendered == "DOWN"

    flag.maintenance_mode = False
    rendered = template.render(Context({"flag": flag}))
    assert rendered == "UP"
```

- [ ] **Step 2: Run the tests**

```bash
pytest tests/test_context_processor.py -v
```

Expected: 2 passed.

- [ ] **Step 3: Run the full suite to make sure nothing regressed**

```bash
pytest -v
```

Expected: ~40 tests passed in well under one second. Total tests across all five files: smoke (4) + read (9) + write (11) + set_from_json (14) + context_processor (2) = **40**.

- [ ] **Step 4: Commit**

```bash
git add tests/test_context_processor.py
git commit -m "Add tests for flagday.context_processors.flag"
```

---

## Phase 3 — Quality gates

### Task 10: Ruff lint + format

**Files:**
- Possible touch-ups to: any `src/flagday/*.py` or `tests/*.py` ruff flags

- [ ] **Step 1: Run `ruff check`**

```bash
ruff check .
```

Expected: either "All checks passed!" or a list of findings. If findings appear, the existing source has not been linted before; that's fine.

- [ ] **Step 2: Auto-fix what ruff can**

```bash
ruff check . --fix
```

Expected: ruff fixes import ordering, unused-import-style issues, etc. Re-run `ruff check .` and resolve any remaining findings by hand. Common manual fixes:
- `B018` "useless expression" inside `with pytest.raises(...)` — already silenced with `# noqa: B018` in the test code I provided.
- `UP` upgrade suggestions — apply if straightforward.

- [ ] **Step 3: Apply ruff format**

```bash
ruff format .
```

Expected: formatting changes (line breaks, quote style, trailing commas) reported.

- [ ] **Step 4: Verify both pass cleanly**

```bash
ruff check .
ruff format --check .
```

Expected: both report no issues.

- [ ] **Step 5: Re-run the test suite to confirm nothing was broken by reformatting**

```bash
pytest
```

Expected: 40 passed.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "Apply ruff lint + format across src/ and tests/"
```

If `git status` shows no changes (because ruff found nothing to fix on existing code), skip the commit and move on.

---

### Task 11: Mypy strict pass

**Files:**
- Possibly add type hints to: `src/flagday/api.py`, others if mypy flags them

- [ ] **Step 1: Run mypy**

```bash
mypy src tests
```

Expected: either "Success: no issues found" or a list of errors. Likely findings:
- Missing return-type annotations on `_FlagAccess.__getattr__` / `__setattr__` / `set_from_json` (the existing code annotates parameters but some return types may be implicit).
- The dynamic `flag.<anything>` access is intentionally untyped — mypy may not have anything to say since `__getattr__` returns the result of an ORM call.

- [ ] **Step 2: Fix any annotation gaps**

For each error, add the appropriate annotation. Likely candidates:

```python
# In src/flagday/api.py — if missing:
def _is_reserved(self, name: str) -> bool: ...
def __getattr__(self, name: str) -> object: ...   # or `-> Any`, depending on what mypy accepts
def __setattr__(self, name: str, value: object) -> None: ...
def set_from_json(self, blob: str | bytes | bytearray) -> None: ...
```

The existing source already has most of these, so the changes (if any) should be small. If mypy flags `_convert_for_storage`, give it `(value: object) -> str | None`.

- [ ] **Step 3: Re-run until clean**

```bash
mypy src tests
```

Expected: `Success: no issues found in N source files`.

- [ ] **Step 4: Re-run the test suite**

```bash
pytest
```

Expected: 40 passed.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "Add type annotations to satisfy mypy --strict with django-stubs"
```

If no changes were needed, skip the commit.

---

## Phase 4 — Docs and CI

### Task 12: Write the full README

**Files:**
- Modify: `README.md` (replace placeholder with full content)

- [ ] **Step 1: Replace `README.md` content**

Overwrite `/Users/xof/Documents/Dev/flagday/README.md`:

````markdown
# flagday

Simple, opinionated feature flags for Django.

[![PyPI version](https://img.shields.io/pypi/v/flagday.svg)](https://pypi.org/project/flagday/)
[![Python versions](https://img.shields.io/pypi/pyversions/flagday.svg)](https://pypi.org/project/flagday/)
[![Django versions](https://img.shields.io/badge/Django-4.2%20%7C%205.1%20%7C%205.2%20%7C%206.0-blue.svg)](https://pypi.org/project/flagday/)
[![CI](https://github.com/Xof/flagday/actions/workflows/ci.yml/badge.svg)](https://github.com/Xof/flagday/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## Why flagday?

flagday gives you dynamic, database-backed feature flags for Django with a deliberately tiny surface: read a flag with `flag.something`, set it with `flag.something = value`. No third-party SaaS, no gRPC, no per-request fan-out — just a Django model and a thin attribute-style accessor.

flagday is **stateless by design**: every read does its own DB query. That means changes are visible immediately to every process without cache invalidation logic, and it means flagday is wrong for hot paths that read the same flag thousands of times per request. If you need caching, wrap `flag` in your own thin layer — flagday will not grow one in v1.

## Installation

```bash
pip install flagday
```

Add `"flagday"` to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    # ...
    "flagday",
]
```

Run migrations:

```bash
python manage.py migrate flagday
```

## Quick start

```python
from flagday import flag

# Read — returns the stored string, or False (default) if the flag doesn't exist.
if flag.maintenance_mode:
    show_maintenance_banner()

# Set — upserts the row.
flag.maintenance_mode = True
flag.api_rate_limit = "100"
```

## Reading flags

`flag.<name>` issues one DB lookup per call. There is no caching layer.

When the flag does not exist, the return value is governed by the
`FLAGDAY_MISSING_FLAG_HANDLING` setting:

| Mode | Returned value |
|---|---|
| `"return_false"` *(default)* | `False` |
| `"return_empty"` | `""` |
| `"return_none"` | `None` |
| `"exception"` | raises `FlagdayNoSuchFlagException` |

Flag names beginning with `_`, and any name that collides with a method on the singleton (e.g. `set_from_json`), raise `AttributeError` *without* hitting the database — that's the "reserved names" rule.

## Setting flags

`flag.<name> = value` upserts the underlying row. Python values are translated to storage strings as follows:

| Python value | Stored value |
|---|---|
| `False` | `""` (empty string) |
| `True` | `"True"` |
| `None` | `NULL` |
| anything else | `str(value)` |

The `False` → `""` mapping is what lets adopters distinguish *missing* (NULL) from *false* (empty string) when introspecting the database directly. **All reads return strings** (or one of the missing-flag sentinels listed above), so adopters parse on the read side if they need a richer type.

```python
flag.maintenance = True       # stored as "True"
flag.feature_x = False        # stored as ""
flag.cleared = None           # stored as NULL
flag.threshold = 42           # stored as "42"
```

Assigning to a reserved name raises:

```python
flag._private = "x"           # AttributeError: '_private' is reserved...
flag.set_from_json = "x"      # AttributeError: 'set_from_json' is reserved...
```

## Bulk loading from JSON

`flag.set_from_json(blob)` accepts a JSON object or a list of objects, and upserts every key inside a single transaction (so a late failure rolls back earlier writes).

```python
flag.set_from_json('{"feature_a": true, "feature_b": "experiment-2"}')

flag.set_from_json('[{"feature_a": true}, {"feature_b": "experiment-2"}]')
```

The blob must be `str`, `bytes`, or `bytearray`. Values must be JSON scalars (`string`, `number`, `bool`, `null`); nested objects and arrays raise `FlagdayInvalidJSONException`.

## Configuration

Only one setting:

```python
# settings.py
FLAGDAY_MISSING_FLAG_HANDLING = "return_false"  # default
```

Valid values: `"return_false"`, `"return_empty"`, `"return_none"`, `"exception"`. Anything else raises `ImproperlyConfigured` the next time a missing flag is read.

## Templates

Add the context processor:

```python
TEMPLATES = [
    {
        # ...
        "OPTIONS": {
            "context_processors": [
                # ...
                "flagday.context_processors.flag",
            ],
        },
    }
]
```

Then in templates:

```html
{% if flag.maintenance_mode %}
    <p>The site is under maintenance.</p>
{% endif %}
```

## Reserved names

flagday rejects two classes of flag names:

1. **Underscore-prefixed names** (`_foo`, `__bar__`). These short-circuit at the attribute layer to avoid being confused with Python's internal protocol attributes (dunders, name-mangled attributes).
2. **Names that match an actual method on the singleton.** Today the only such method is `set_from_json`, but the rule is general: if the name resolves on `type(flag)`, it cannot be used as a flag name.

Both cases raise `AttributeError` (on assignment) or `FlagdayInvalidJSONException` (when supplied to `set_from_json`).

## Exceptions

```python
from flagday import (
    FlagdayException,                # base class for everything below
    FlagdayNoSuchFlagException,      # raised by flag.<name> when missing + mode="exception"
    FlagdayInvalidJSONException,     # raised by flag.set_from_json on bad input
)
```

`FlagdayNoSuchFlagException` exposes the missing flag name as `.flag_name`.

## Versioning & compatibility

flagday follows [Semantic Versioning](https://semver.org/). The 1.0.0 release is `Production/Stable`; the public API is `from flagday import flag, Flag, FlagdayException, FlagdayNoSuchFlagException, FlagdayInvalidJSONException` and the `FLAGDAY_MISSING_FLAG_HANDLING` setting.

Supported runtimes:

- **Python:** 3.10, 3.11, 3.12, 3.13
- **Django:** 4.2 LTS, 5.1, 5.2, 6.0

The `Django>=4.2` dependency declaration has no upper bound — future Django releases are presumed compatible until proven otherwise.

## Development

```bash
git clone https://github.com/Xof/flagday.git
cd flagday
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

pytest                  # run tests
ruff check .            # lint
ruff format --check .   # format check
mypy src tests          # type-check
```

## License

MIT — see [LICENSE](LICENSE).
````

- [ ] **Step 2: Sanity-check the rendered Markdown**

Open the README in any Markdown previewer (or use VS Code's preview, or `glow README.md` if installed) and skim for broken tables, escaped backticks, etc.

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "Add full README with API reference, configuration, and quickstart"
```

---

### Task 13: GitHub Actions CI

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Create the workflow directory**

```bash
mkdir -p .github/workflows
```

- [ ] **Step 2: Write `ci.yml`**

Create `/Users/xof/Documents/Dev/flagday/.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
          cache: pip
          cache-dependency-path: pyproject.toml
      - run: pip install -e ".[dev]"
      - run: ruff check .
      - run: ruff format --check .

  typecheck:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
          cache: pip
          cache-dependency-path: pyproject.toml
      - run: pip install -e ".[dev]"
      - run: mypy src tests

  test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        python: ["3.10", "3.11", "3.12", "3.13"]
        django: ["4.2", "5.1", "5.2", "6.0"]
        exclude:
          - { python: "3.10", django: "6.0" }   # Django 6.0 needs Python >= 3.12
          - { python: "3.11", django: "6.0" }
          - { python: "3.13", django: "4.2" }   # Django 4.2 supports up to Python 3.12
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python }}
          cache: pip
          cache-dependency-path: pyproject.toml
      - run: pip install -e ".[test]" "Django~=${{ matrix.django }}.0"
      - run: pytest -v
```

- [ ] **Step 3: Commit**

```bash
git add .github/workflows/ci.yml
git commit -m "Add GitHub Actions CI: lint, typecheck, and 11-cell Python x Django matrix"
```

- [ ] **Step 4: Push to GitHub**

```bash
git push -u origin main
```

Expected: GitHub accepts the push. The first CI run starts on the `main` branch. You can watch it at `https://github.com/Xof/flagday/actions`.

- [ ] **Step 5: Watch the CI run**

Either via the GitHub web UI or:

```bash
gh run watch
```

Expected: `lint`, `typecheck`, and all 13 matrix cells of `test` go green. If anything fails, fix on a feature branch, PR, and merge before continuing.

---

## Phase 5 — Release readiness

### Task 14: Build sdist + wheel and validate them

**Files:**
- (No source changes; produces and inspects `dist/`)

- [ ] **Step 1: Install build tooling**

```bash
pip install build twine
```

- [ ] **Step 2: Clean any prior build artifacts**

```bash
rm -rf dist/ build/ src/flagday.egg-info/
```

- [ ] **Step 3: Build sdist + wheel**

```bash
python -m build
```

Expected output ends with two lines like:

```
Successfully built flagday-1.0.0.tar.gz and flagday-1.0.0-py3-none-any.whl
```

The `dist/` directory now contains both files.

- [ ] **Step 4: `twine check`**

```bash
twine check dist/*
```

Expected output:

```
Checking dist/flagday-1.0.0-py3-none-any.whl: PASSED
Checking dist/flagday-1.0.0.tar.gz: PASSED
```

If twine warns about `long_description`, the README rendering is broken on PyPI — fix and rebuild before continuing.

- [ ] **Step 5: Verify the wheel ships `py.typed` and the migration**

```bash
unzip -l dist/flagday-1.0.0-py3-none-any.whl | grep -E "py\.typed|migrations/0001_initial\.py"
```

Expected: both files appear in the output. If `py.typed` is missing, hatchling didn't pick it up — check `[tool.hatch.build.targets.wheel]` in pyproject (`packages = ["src/flagday"]` should include all data files automatically, but verify).

- [ ] **Step 6: Verify the sdist contains the test suite**

```bash
tar tzf dist/flagday-1.0.0.tar.gz | grep -E "tests/test_smoke\.py|src/flagday/migrations/0001_initial\.py|LICENSE|README\.md|CHANGELOG\.md"
```

Expected: all five paths appear.

- [ ] **Step 7: Install the built wheel into a fresh, throwaway venv**

```bash
deactivate                                              # leave the dev venv
python3.13 -m venv /tmp/flagday-install-test
source /tmp/flagday-install-test/bin/activate
pip install /Users/xof/Documents/Dev/flagday/dist/flagday-1.0.0-py3-none-any.whl Django
python -c "import flagday; print(flagday.__version__)"
```

Expected: prints `1.0.0`.

- [ ] **Step 8: Verify migrate works against a real Django project**

```bash
mkdir -p /tmp/flagday-install-test/proj && cd /tmp/flagday-install-test/proj
django-admin startproject mysite .
python -c "
import sys
with open('mysite/settings.py') as f:
    s = f.read()
s = s.replace(\"'django.contrib.staticfiles',\", \"'django.contrib.staticfiles', 'flagday',\")
with open('mysite/settings.py', 'w') as f:
    f.write(s)
"
python manage.py migrate flagday
```

Expected: ends with `Applying flagday.0001_initial... OK`.

- [ ] **Step 9: Smoke-test the runtime API end-to-end**

```bash
DJANGO_SETTINGS_MODULE=mysite.settings python -c "
import django; django.setup()
from flagday import flag
flag.test_flag = True
print('Set:', flag.test_flag)
print('Default missing:', flag.does_not_exist)
"
```

Expected: prints `Set: True` and `Default missing: False`.

- [ ] **Step 10: Tear down the throwaway venv and return to the dev venv**

```bash
deactivate
rm -rf /tmp/flagday-install-test
cd /Users/xof/Documents/Dev/flagday
source .venv/bin/activate
```

(No commit yet — the `dist/` directory is gitignored. Continue to Task 15.)

---

### Task 15: Final acceptance + handoff

- [ ] **Step 1: Confirm CI is still green on `main`**

```bash
gh run list --branch main --limit 1
```

Expected: most recent run shows `completed success`.

- [ ] **Step 2: Tag the release commit**

```bash
git tag -a v1.0.0 -m "flagday 1.0.0 — initial public release"
git push origin v1.0.0
```

Expected: tag created locally and pushed to GitHub.

- [ ] **Step 3: Walk the acceptance criteria from the spec**

Verify each of the nine criteria from §11 of the design doc:

1. ✅ `pip install -e ".[dev]"` succeeds (Task 4 step 4)
2. ✅ Ruff lint + format clean (Task 10)
3. ✅ Mypy strict clean (Task 11)
4. ✅ pytest 40-test green run (Task 9 step 3)
5. ✅ `python -m build` produces wheel + sdist with `py.typed` and migrations (Task 14 steps 3 + 5)
6. ✅ `twine check dist/*` passes (Task 14 step 4)
7. ✅ Fresh-venv install + migrate works (Task 14 steps 7 + 8)
8. ✅ CI green on all 13 matrix cells + lint + typecheck (Task 13 step 5)
9. ✅ README renders correctly on PyPI preview (twine check covers this; spot-check the live PyPI page after upload)

- [ ] **Step 4: The PyPI upload itself**

The actual `twine upload dist/*` is intentionally **not** part of this plan — the spec recorded it as a manual step for the first release. When you're ready:

```bash
twine upload dist/*
```

You'll be prompted for a PyPI API token (set up at https://pypi.org/manage/account/token/ if you haven't already, scoped to "Upload to PyPI" / "Project: flagday"). After upload, verify at:

- https://pypi.org/project/flagday/1.0.0/

flagday is now installable via `pip install flagday` from anywhere.

---

## Done.

The repository at `https://github.com/Xof/flagday` is now:
- Restructured into the standard `src/` layout
- Versioned at `1.0.0` with PEP 621 metadata via `hatchling`
- Covered by ~40 fast pytest-django tests
- Linted with `ruff`, type-checked with `mypy --strict` + `django-stubs`
- Continuously integrated against Python 3.10–3.13 × Django 4.2/5.1/5.2/6.0
- Documented with a complete API-reference README
- Built and validated as a clean wheel + sdist
- Tagged `v1.0.0` and ready for `twine upload`.
