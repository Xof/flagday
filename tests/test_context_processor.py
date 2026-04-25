"""Tests for the `flagday.context_processors.flag` template helper."""

from django.template import Engine, RequestContext
from django.test import RequestFactory

from flagday import flag
from flagday.context_processors import flag as flag_context_processor


def test_processor_returns_singleton() -> None:
    request = RequestFactory().get("/")
    result = flag_context_processor(request)
    assert "flag" in result
    assert result["flag"] is flag


def test_template_picks_up_flag_via_context_processor() -> None:
    """End-to-end: render a template that uses {% if flag.foo %} and
    confirm the context processor (not a manually-supplied dict entry)
    is what makes `flag` available inside the template.

    Uses a fresh Engine to avoid cross-test interference with Django's
    default Engine singleton, and RequestContext (not bare Context),
    because context processors only fire under RequestContext."""
    request = RequestFactory().get("/")
    engine = Engine(context_processors=["flagday.context_processors.flag"])
    template = engine.from_string(
        "{% if flag.maintenance_mode %}DOWN{% else %}UP{% endif %}"
    )

    flag.maintenance_mode = True
    # Empty dict — `flag` MUST come from the context processor, not us.
    rendered = template.render(RequestContext(request, {}))
    assert rendered == "DOWN"

    flag.maintenance_mode = False
    rendered = template.render(RequestContext(request, {}))
    assert rendered == "UP"
