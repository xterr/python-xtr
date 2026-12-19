from __future__ import annotations

from tests.support.response_events import response_event
from xtr_csp.event_listener import ClickjackingListener

FRAME_OPTIONS = "x-frame-options"


def test_a_page_under_a_denied_path_may_not_be_framed() -> None:
    event = response_event("https://shop.example.com/account")

    ClickjackingListener({"^/": "DENY"}).on_response(event)

    assert event.headers[FRAME_OPTIONS] == "DENY"


def test_a_page_under_a_same_origin_path_may_be_framed_by_the_application_only() -> None:
    event = response_event("https://shop.example.com/account")

    ClickjackingListener({"^/account": "SAMEORIGIN"}).on_response(event)

    assert event.headers[FRAME_OPTIONS] == "SAMEORIGIN"


def test_a_page_under_an_allowed_path_is_sent_no_header() -> None:
    event = response_event("https://shop.example.com/embed/player")

    ClickjackingListener({"^/embed/": "ALLOW", "^/": "DENY"}).on_response(event)

    assert FRAME_OPTIONS not in event.headers


def test_the_first_path_matching_wins() -> None:
    event = response_event("https://shop.example.com/account")

    ClickjackingListener({"^/account": "SAMEORIGIN", "^/": "DENY"}).on_response(event)

    assert event.headers[FRAME_OPTIONS] == "SAMEORIGIN"


def test_a_page_under_no_configured_path_is_sent_no_header() -> None:
    event = response_event("https://shop.example.com/books")

    ClickjackingListener({"^/account": "DENY"}).on_response(event)

    assert FRAME_OPTIONS not in event.headers


def test_a_path_is_searched_not_matched_from_its_start() -> None:
    event = response_event("https://shop.example.com/en/admin/users")

    ClickjackingListener({"/admin/": "DENY"}).on_response(event)

    assert event.headers[FRAME_OPTIONS] == "DENY"


def test_a_value_the_response_already_carries_is_kept() -> None:
    event = response_event(headers={"X-Frame-Options": "SAMEORIGIN"})

    ClickjackingListener({"^/": "DENY"}).on_response(event)

    assert event.headers.getlist(FRAME_OPTIONS) == ["SAMEORIGIN"]
