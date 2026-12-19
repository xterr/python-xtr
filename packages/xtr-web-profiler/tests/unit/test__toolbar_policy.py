from __future__ import annotations

import re

from starlette.datastructures import Headers, MutableHeaders
from xtr_csp.event_listener import NONCE_STATE_KEY

from xtr_web_profiler._toolbar_policy import disable_csp, let_nonces_through, toolbar_nonces

_NONCES = {"csp_script_nonce": "s1", "csp_style_nonce": "t1"}


def test_the_nonces_a_toolbar_fragment_sends_back_are_reused() -> None:
    request_headers = Headers({"x-profiler-script-nonce": "abc", "x-profiler-style-nonce": "def"})

    nonces = toolbar_nonces(request_headers, {NONCE_STATE_KEY: "page"})

    assert nonces == {"csp_script_nonce": "abc", "csp_style_nonce": "def"}


def test_both_nonces_are_the_one_the_pages_policy_was_sent_with() -> None:
    nonces = toolbar_nonces(Headers({}), {NONCE_STATE_KEY: "page"})

    assert nonces == {"csp_script_nonce": "page", "csp_style_nonce": "page"}


def test_a_page_sent_without_a_nonce_gets_one_fresh_nonce_for_both() -> None:
    nonces = toolbar_nonces(Headers({}), {})

    assert nonces["csp_script_nonce"] == nonces["csp_style_nonce"]
    assert re.fullmatch(r"[A-Za-z0-9_-]{22}", nonces["csp_script_nonce"])


def test_the_nonces_join_every_policy_the_response_carries() -> None:
    policy = "default-src 'self'"
    headers = MutableHeaders(
        {
            "content-security-policy": policy,
            "content-security-policy-report-only": policy,
            "x-content-security-policy": policy,
        }
    )

    let_nonces_through(headers, _NONCES)

    assert set(headers.values()) == {
        (
            "default-src 'self'; script-src 'self' 'unsafe-inline' 'nonce-s1'; "
            "style-src 'self' 'unsafe-inline' 'nonce-t1'"
        )
    }


def test_a_response_without_a_policy_is_left_alone() -> None:
    headers = MutableHeaders({"content-type": "text/html"})

    let_nonces_through(headers, _NONCES)

    assert dict(headers) == {"content-type": "text/html"}


def test_disabling_removes_every_policy_header() -> None:
    headers = MutableHeaders(
        {
            "content-security-policy": "default-src 'self'",
            "content-security-policy-report-only": "default-src 'self'",
            "x-content-security-policy": "default-src 'self'",
            "content-type": "text/html",
        }
    )

    disable_csp(headers)

    assert dict(headers) == {"content-type": "text/html"}
