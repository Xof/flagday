"""Template context processors for flagday."""

from typing import Any

from django.http import HttpRequest

# Aliased to ``_flag`` because this module's public name ``flag`` is the context
# processor function itself, registered by dotted path as
# "flagday.context_processors.flag".
from flagday.api import flag as _flag


def flag(request: HttpRequest) -> dict[str, Any]:
    """Inject the flagday singleton into the template context as ``flag``.

    Add to your project's TEMPLATES setting::

        TEMPLATES = [
            {
                ...
                "OPTIONS": {
                    "context_processors": [
                        ...
                        "flagday.context_processors.flag",
                    ],
                },
            },
        ]

    Then in templates::

        {% if flag.maintenance_mode %}
            <p>Under maintenance.</p>
        {% endif %}
    """
    # `request` is unused but required by Django's context-processor signature;
    # the singleton is stateless and request-independent, so we expose it as-is.
    return {"flag": _flag}
