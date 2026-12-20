from __future__ import annotations

from tests.support.response_events import response_event
from xtr_csp.event_listener import CrossOriginIsolationListener

ISOLATED = {
    "Cross-Origin-Embedder-Policy": "require-corp",
    "Cross-Origin-Opener-Policy": "same-origin",
}


def test_a_page_under_a_configured_path_is_sent_its_headers() -> None:
    event = response_event("https://shop.example.com/editor/1")

    CrossOriginIsolationListener({"^/editor/": ISOLATED}).on_response(event)

    assert (
        event.headers["cross-origin-embedder-policy"],
        event.headers["cross-origin-opener-policy"],
    ) == ("require-corp", "same-origin")


def test_the_first_path_matching_wins() -> None:
    event = response_event("https://shop.example.com/editor/1")

    CrossOriginIsolationListener(
        {"^/editor/": ISOLATED, "^/": {"Cross-Origin-Resource-Policy": "same-site"}}
    ).on_response(event)

    assert "cross-origin-resource-policy" not in event.headers


def test_a_page_under_no_configured_path_is_sent_nothing() -> None:
    event = response_event("https://shop.example.com/books")

    CrossOriginIsolationListener({"^/editor/": ISOLATED}).on_response(event)

    assert "cross-origin-embedder-policy" not in event.headers


def test_a_header_the_response_already_carries_is_kept_and_the_others_written() -> None:
    event = response_event(
        "https://shop.example.com/editor/1",
        headers={"Cross-Origin-Embedder-Policy": "credentialless"},
    )

    CrossOriginIsolationListener({"^/editor/": ISOLATED}).on_response(event)

    assert (
        event.headers.getlist("cross-origin-embedder-policy"),
        event.headers["cross-origin-opener-policy"],
    ) == (["credentialless"], "same-origin")
