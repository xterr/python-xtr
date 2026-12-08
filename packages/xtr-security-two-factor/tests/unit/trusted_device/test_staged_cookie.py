"""The trusted-browser cookie staged on a request, until a response carries it."""

from __future__ import annotations

from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.sign_in import a_request
from xtr_security_two_factor.trusted_device._staged_cookie import (
    stage_cookie,
    take_staged_cookie,
)
from xtr_security_two_factor.trusted_device.trusted_device_cookie import TrustedDeviceCookie


def test_a_staged_cookie_is_taken_once() -> None:
    bag: dict[str, object] = {}
    cookie = TrustedDeviceCookie("trusted", "value")

    stage_cookie(a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag), cookie)

    assert take_staged_cookie(bag) is cookie
    assert take_staged_cookie(bag) is None


def test_the_last_cookie_staged_wins() -> None:
    bag: dict[str, object] = {}
    request = a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)
    stage_cookie(request, TrustedDeviceCookie("trusted", "first"))
    cleared = TrustedDeviceCookie("trusted")

    stage_cookie(request, cleared)

    assert take_staged_cookie(bag) is cleared


def test_a_request_with_no_state_bag_stages_nothing() -> None:
    stage_cookie(a_request(), TrustedDeviceCookie("trusted", "value"))


def test_something_else_under_the_key_is_no_cookie() -> None:
    assert take_staged_cookie({"_xtr_two_factor_trusted_device_cookie": "not a cookie"}) is None
