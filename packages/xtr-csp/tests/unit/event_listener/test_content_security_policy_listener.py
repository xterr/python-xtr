from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.response_events import response_event
from xtr_csp import NonceGenerator, Policy, PolicyContext, PolicyHeaders, ShaComputer
from xtr_csp.event_listener import NONCE_STATE_KEY, write_content_security_policy
from xtr_csp.exception import PolicySealedError

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from xtr_http_kernel import ResponseEvent

CSP = "content-security-policy"
ALERT_HASH = "sha256-bhHHL3z2vDgxUt0W3dWQOrprscmda2Y5pLsLg4GF+pI="
HTML = "text/html; charset=utf-8"
IMMUTABLE = "public, max-age=31536000, immutable"


def _headers_of(enforce: Mapping[str, Sequence[str] | bool | str]) -> PolicyHeaders:
    return PolicyHeaders(
        Policy.from_mapping(enforce).directives, Policy.from_mapping({}).directives
    )


def _context() -> PolicyContext:
    return PolicyContext(NonceGenerator(), ShaComputer("sha256"))


def _page(cache_control: str | None = None, *, status: int = 200) -> ResponseEvent:
    """Return the event of an HTML page, sent with ``cache_control`` when given."""
    headers = {"Content-Type": HTML}
    if cache_control is not None:
        headers["Cache-Control"] = cache_control
    return response_event(status=status, headers=headers)


def _script(cache_control: str = IMMUTABLE) -> ResponseEvent:
    """Return the event of a built script, sent the way an asset is: cached for good."""
    return response_event(
        "https://shop.example.com/build/assets/main-A1.js",
        headers={"Content-Type": "application/javascript", "Cache-Control": cache_control},
    )


STRICT = _headers_of({"default-src": ["self"]})
IMAGES_ONLY = _headers_of({"img-src": ["self"]})
CLOSED = _headers_of({"default-src": ["none"]})


def test_the_policy_carries_the_requests_nonce_for_scripts_and_styles() -> None:
    event = _page()
    context = _context()

    write_content_security_policy(event, STRICT, context)

    nonce = context.nonce("script")
    assert event.headers[CSP] == (
        f"default-src 'self'; script-src 'self' 'nonce-{nonce}'; style-src 'self' 'nonce-{nonce}'"
    )


@pytest.mark.parametrize(
    "media_type",
    ["text/html", "text/html; charset=utf-8", "TEXT/HTML", "application/xhtml+xml"],
)
def test_an_html_document_gets_the_nonce_before_its_body_asks_for_it(media_type: str) -> None:
    event = response_event(headers={"Content-Type": media_type})
    context = _context()

    write_content_security_policy(event, STRICT, context)

    assert context.nonce_issued()


@pytest.mark.parametrize(
    "media_type",
    ["application/javascript", "text/css", "application/json", "text/plain", "text/htmlx"],
)
def test_a_response_that_is_no_html_document_gets_no_nonce_it_did_not_ask_for(
    media_type: str,
) -> None:
    event = response_event(headers={"Content-Type": media_type})
    context = _context()

    write_content_security_policy(event, STRICT, context)

    assert (context.nonce_issued(), event.headers[CSP]) == (False, "default-src 'self'")


def test_a_response_with_no_media_type_gets_no_nonce_it_did_not_ask_for() -> None:
    context = _context()

    write_content_security_policy(response_event(), STRICT, context)

    assert not context.nonce_issued()


def test_a_built_script_cached_for_good_keeps_its_caching() -> None:
    event = _script()

    write_content_security_policy(event, STRICT, _context())

    assert event.headers["cache-control"] == IMMUTABLE


def test_a_built_script_carries_the_policy_without_a_nonce() -> None:
    event = _script()

    write_content_security_policy(event, STRICT, _context())

    assert (event.headers[CSP], NONCE_STATE_KEY in event.state) == ("default-src 'self'", False)


def test_a_response_that_is_no_html_document_but_asked_for_the_nonce_is_made_private() -> None:
    event = _script()
    context = _context()
    nonce = context.nonce("script")

    write_content_security_policy(event, STRICT, context)

    assert (event.headers["cache-control"], event.state[NONCE_STATE_KEY]) == (
        "max-age=31536000, immutable, private",
        nonce,
    )


def test_the_nonce_is_kept_on_the_request_state() -> None:
    event = _page()
    context = _context()

    write_content_security_policy(event, STRICT, context)

    assert event.state[NONCE_STATE_KEY] == context.nonce("script")


def test_the_nonce_the_page_asked_for_first_is_the_one_sent() -> None:
    event = _page()
    context = _context()
    nonce = context.nonce("style")

    write_content_security_policy(event, STRICT, context)

    assert f"'nonce-{nonce}'" in event.headers[CSP]


def test_a_hash_the_page_added_is_sent() -> None:
    event = _page()
    context = _context()
    context.add_hash("script-src", ALERT_HASH)

    write_content_security_policy(event, STRICT, context)

    assert f"'{ALERT_HASH}'" in event.headers[CSP]


def test_a_hash_a_response_that_is_no_html_document_added_is_sent() -> None:
    event = response_event(headers={"Content-Type": "image/svg+xml"})
    context = _context()
    context.add_hash("style-src", ALERT_HASH)

    write_content_security_policy(event, STRICT, context)

    assert event.headers[CSP] == f"default-src 'self'; style-src 'self' '{ALERT_HASH}'"


def test_a_response_with_a_nonce_is_made_private() -> None:
    event = _page()

    write_content_security_policy(event, STRICT, _context())

    assert event.headers["cache-control"] == "private"


def test_a_public_response_with_a_nonce_is_made_private_and_keeps_its_other_directives() -> None:
    event = _page("public, max-age=60")

    write_content_security_policy(event, STRICT, _context())

    assert event.headers["cache-control"] == "max-age=60, private"


@pytest.mark.parametrize("directive", ["private", "no-store", "Private, max-age=0"])
def test_a_response_no_shared_cache_keeps_is_left_as_it_is(directive: str) -> None:
    event = _page(directive)

    write_content_security_policy(event, STRICT, _context())

    assert event.headers["cache-control"] == directive


def test_a_policy_leaving_inline_code_alone_mints_no_nonce() -> None:
    event = _page()
    context = _context()

    write_content_security_policy(event, IMAGES_ONLY, context)

    assert (event.headers[CSP], context.nonce_issued()) == ("img-src 'self'", False)


def test_a_response_with_no_nonce_stays_cacheable_and_keeps_none_on_the_state() -> None:
    event = _page()

    write_content_security_policy(event, IMAGES_ONLY, _context())

    assert ("cache-control" in event.headers, NONCE_STATE_KEY in event.state) == (False, False)


def test_a_policy_closed_to_all_scripts_and_styles_mints_no_nonce() -> None:
    event = _page()
    context = _context()

    write_content_security_policy(event, CLOSED, context)

    assert (event.headers[CSP], context.nonce_issued()) == ("default-src 'none'", False)


def test_a_policy_closed_to_all_scripts_and_styles_leaves_the_response_cacheable() -> None:
    event = _page()

    write_content_security_policy(event, CLOSED, _context())

    assert ("cache-control" in event.headers, NONCE_STATE_KEY in event.state) == (False, False)


def test_a_closed_policy_stays_closed_to_a_nonce_the_page_asked_for() -> None:
    event = _page()
    context = _context()
    _ = context.nonce("script")

    write_content_security_policy(event, CLOSED, context)

    assert event.headers[CSP] == "default-src 'none'"


def test_a_response_the_policy_does_not_apply_to_gets_nothing() -> None:
    event = _page(status=302)
    context = _context()

    write_content_security_policy(event, STRICT, context)

    assert (CSP in event.headers, context.nonce_issued(), NONCE_STATE_KEY in event.state) == (
        False,
        False,
        False,
    )


def test_the_context_is_sealed_once_the_policy_is_written() -> None:
    context = _context()

    write_content_security_policy(_page(), STRICT, context)

    with pytest.raises(PolicySealedError):
        context.add_hash("script-src", ALERT_HASH)


def test_the_context_is_sealed_even_when_the_policy_does_not_apply() -> None:
    context = _context()

    write_content_security_policy(_page(status=301), STRICT, context)

    with pytest.raises(PolicySealedError):
        context.add_hash("script-src", ALERT_HASH)
