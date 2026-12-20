from __future__ import annotations

from tests.support.response_events import response_event
from xtr_csp.event_listener import ReferrerPolicyListener


def test_it_sends_the_policies_in_order_of_preference() -> None:
    event = response_event()

    ReferrerPolicyListener(("no-referrer", "strict-origin-when-cross-origin")).on_response(event)

    assert event.headers["referrer-policy"] == "no-referrer, strict-origin-when-cross-origin"


def test_a_policy_the_response_already_carries_is_kept() -> None:
    event = response_event(headers={"Referrer-Policy": "origin"})

    ReferrerPolicyListener(("no-referrer",)).on_response(event)

    assert event.headers.getlist("referrer-policy") == ["origin"]
