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
