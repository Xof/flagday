# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- Flag names are now validated against the 255-character `name` column before
  writing. `flag.<name> = ...` raises `ValueError` and `flag.set_from_json(...)`
  raises `FlagdayInvalidJSONException` for an over-long name, instead of relying
  on backend-specific truncation (SQLite) or a DB-layer error (PostgreSQL).
- An invalid `FLAGDAY_MISSING_FLAG_HANDLING` setting is now rejected at startup
  (in `AppConfig.ready()`), not only when a missing flag is first read.

### Documentation
- Corrected the README "Reading flags" section: on *read*, a name matching a
  singleton method (e.g. `set_from_json`) resolves to that method; the
  reserved-name `AttributeError` rejection applies to writes and to
  `set_from_json` keys, not to reads.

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
