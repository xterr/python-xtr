from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.response_events import response_event
from xtr_csp import NonceGenerator, Policy, PolicyContext, PolicyHeaders, ShaComputer
from xtr_csp.event_listener import NONCE_STATE_KEY, write_content_security_policy
from xtr_csp.exception import PolicySealedError

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

CSP = "content-security-policy"
ALERT_HASH = "sha256-bhHHL3z2vDgxUt0W3dWQOrprscmda2Y5pLsLg4GF+pI="


def _headers_of(enforce: Mapping[str, Sequence[str] | bool | str]) -> PolicyHeaders:
    return PolicyHeaders(
        Policy.from_mapping(enforce).directives, Policy.from_mapping({}).directives
    )


def _context() -> PolicyContext:
    return PolicyContext(NonceGenerator(), ShaComputer("sha256"))


STRICT = _headers_of({"default-src": ["self"]})
IMAGES_ONLY = _headers_of({"img-src": ["self"]})
CLOSED = _headers_of({"default-src": ["none"]})


def test_the_policy_carries_the_requests_nonce_for_scripts_and_styles() -> None:
    event = response_event()
    context = _context()

    write_content_security_policy(event, STRICT, context)

    nonce = context.nonce("script")
    assert event.headers[CSP] == (
        f"default-src 'self'; script-src 'self' 'nonce-{nonce}'; style-src 'self' 'nonce-{nonce}'"
    )


def test_the_nonce_is_kept_on_the_request_state() -> None:
    event = response_event()
    context = _context()

    write_content_security_policy(event, STRICT, context)

    assert event.state[NONCE_STATE_KEY] == context.nonce("script")


def test_the_nonce_the_page_asked_for_first_is_the_one_sent() -> None:
    event = response_event()
    context = _context()
    nonce = context.nonce("style")

    write_content_security_policy(event, STRICT, context)

    assert f"'nonce-{nonce}'" in event.headers[CSP]


def test_a_hash_the_page_added_is_sent() -> None:
    event = response_event()
    context = _context()
    context.add_hash("script-src", ALERT_HASH)

    write_content_security_policy(event, STRICT, context)

    assert f"'{ALERT_HASH}'" in event.headers[CSP]


def test_a_response_with_a_nonce_is_made_private() -> None:
    event = response_event()

    write_content_security_policy(event, STRICT, _context())

    assert event.headers["cache-control"] == "private"


def test_a_public_response_with_a_nonce_is_made_private_and_keeps_its_other_directives() -> None:
    event = response_event(headers={"Cache-Control": "public, max-age=60"})

    write_content_security_policy(event, STRICT, _context())

    assert event.headers["cache-control"] == "max-age=60, private"


@pytest.mark.parametrize("directive", ["private", "no-store", "Private, max-age=0"])
def test_a_response_no_shared_cache_keeps_is_left_as_it_is(directive: str) -> None:
    event = response_event(headers={"Cache-Control": directive})

    write_content_security_policy(event, STRICT, _context())

    assert event.headers["cache-control"] == directive


def test_a_policy_leaving_inline_code_alone_mints_no_nonce() -> None:
    event = response_event()
    context = _context()

    write_content_security_policy(event, IMAGES_ONLY, context)

    assert (event.headers[CSP], context.nonce_issued()) == ("img-src 'self'", False)


def test_a_response_with_no_nonce_stays_cacheable_and_keeps_none_on_the_state() -> None:
    event = response_event()

    write_content_security_policy(event, IMAGES_ONLY, _context())

    assert ("cache-control" in event.headers, NONCE_STATE_KEY in event.state) == (False, False)


def test_a_policy_closed_to_all_scripts_and_styles_mints_no_nonce() -> None:
    event = response_event()
    context = _context()

    write_content_security_policy(event, CLOSED, context)

    assert (event.headers[CSP], context.nonce_issued()) == ("default-src 'none'", False)


def test_a_policy_closed_to_all_scripts_and_styles_leaves_the_response_cacheable() -> None:
    event = response_event()

    write_content_security_policy(event, CLOSED, _context())

    assert ("cache-control" in event.headers, NONCE_STATE_KEY in event.state) == (False, False)


def test_a_closed_policy_stays_closed_to_a_nonce_the_page_asked_for() -> None:
    event = response_event()
    context = _context()
    _ = context.nonce("script")

    write_content_security_policy(event, CLOSED, context)

    assert event.headers[CSP] == "default-src 'none'"


def test_a_response_the_policy_does_not_apply_to_gets_nothing() -> None:
    event = response_event(status=302)
    context = _context()

    write_content_security_policy(event, STRICT, context)

    assert (CSP in event.headers, context.nonce_issued(), NONCE_STATE_KEY in event.state) == (
        False,
        False,
        False,
    )


def test_the_context_is_sealed_once_the_policy_is_written() -> None:
    context = _context()

    write_content_security_policy(response_event(), STRICT, context)

    with pytest.raises(PolicySealedError):
        context.add_hash("script-src", ALERT_HASH)


def test_the_context_is_sealed_even_when_the_policy_does_not_apply() -> None:
    context = _context()

    write_content_security_policy(response_event(status=301), STRICT, context)

    with pytest.raises(PolicySealedError):
        context.add_hash("script-src", ALERT_HASH)
