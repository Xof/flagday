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
