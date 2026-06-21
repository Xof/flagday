"""Minimal Django settings for the flagday test suite.

The DB is in-memory SQLite so tests are fast and require no setup.
INSTALLED_APPS is just flagday — nothing the suite exercises needs the
contrib apps, so they're left out; add one back if a test ever requires it.
"""

SECRET_KEY = "flagday-test"
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
INSTALLED_APPS = ["flagday"]
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
