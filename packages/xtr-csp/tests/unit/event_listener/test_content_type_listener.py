from __future__ import annotations

from tests.support.response_events import response_event
from xtr_csp.event_listener import ContentTypeListener


def test_it_forbids_guessing_the_media_type() -> None:
    event = response_event()

    ContentTypeListener().on_response(event)

    assert event.headers["x-content-type-options"] == "nosniff"


def test_a_value_the_response_already_carries_is_kept() -> None:
    event = response_event(headers={"X-Content-Type-Options": "custom"})

    ContentTypeListener().on_response(event)

    assert event.headers.getlist("x-content-type-options") == ["custom"]
