"""Template context processors for flagday."""

from flagday.api import flag as _flag


def flag(request):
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
