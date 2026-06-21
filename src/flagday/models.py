"""Database models for flagday.

Flag is intentionally minimal: a unique name and a free-form text value.
The ``null=True`` on value is what lets a caller distinguish ``None``
(stored as NULL) from the empty string (stored as '', the conversion
target for Python ``False``). The asymmetry is deliberate and
load-bearing for the API contract — see the API design spec. (That standalone
spec has since been removed; the rationale now lives in this docstring, the
README's "Setting flags" section, and the CHANGELOG.)
"""

from django.db import models


class Flag(models.Model):
    name = models.CharField(max_length=255, unique=True)
    value = models.TextField(null=True, blank=True)

    class Meta:
        verbose_name = "feature flag"
        verbose_name_plural = "feature flags"

    def __str__(self) -> str:
        return self.name
