"""Writing the staged trusted-browser cookie onto the response about to leave."""

from __future__ import annotations

from starlette.datastructures import MutableHeaders
from xtr_http_kernel.event.response_event import ResponseEvent

from tests.support.sign_in import a_request
from xtr_security_two_factor.trusted_device._staged_cookie import take_staged_cookie
from xtr_security_two_factor.trusted_device.trusted_device_cookie import TrustedDeviceCookie
from xtr_security_two_factor.trusted_device.trusted_device_cookie_listener import (
    PRIORITY,
    TrustedDeviceCookieListener,
)


def _response(bag: dict[str, object], status: int = 302) -> ResponseEvent:
    return ResponseEvent(a_request(), bag, status, MutableHeaders({"Set-Cookie": "session=1"}))


def test_the_listener_writes_at_the_remember_me_cookies_stage() -> None:
    assert TrustedDeviceCookieListener.get_subscribed_events() == {
        ResponseEvent: ("on_kernel_response", PRIORITY),
    }
    assert PRIORITY == 0


def test_a_staged_cookie_is_appended_beside_the_others() -> None:
    cookie = TrustedDeviceCookie("trusted", "value")
    bag: dict[str, object] = {"_xtr_two_factor_trusted_device_cookie": cookie}
    event = _response(bag)

    TrustedDeviceCookieListener().on_kernel_response(event)

    assert event.headers.getlist("set-cookie") == ["session=1", cookie.header_value()]
    assert take_staged_cookie(bag) is None


def test_a_staged_cookie_leaves_with_a_server_error_too() -> None:
    """The record already holds the validator the cookie carries.

    Held back, the browser would present the validator the record replaced,
    and once the grace ran out that reads as a copied cookie: every browser of
    the user forgotten. A cleared cookie must leave as well, or a forgotten
    browser keeps presenting it.
    """
    cookie = TrustedDeviceCookie("trusted", "rotated")
    event = _response({"_xtr_two_factor_trusted_device_cookie": cookie}, 500)

    TrustedDeviceCookieListener().on_kernel_response(event)

    assert event.headers.getlist("set-cookie") == ["session=1", cookie.header_value()]


def test_a_request_that_staged_nothing_is_left_alone() -> None:
    event = _response({})

    TrustedDeviceCookieListener().on_kernel_response(event)

    assert event.headers.getlist("set-cookie") == ["session=1"]
