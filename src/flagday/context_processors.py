"""Template context processors for flagday."""

from typing import Any

from django.http import HttpRequest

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
    return {"flag": _flag}
