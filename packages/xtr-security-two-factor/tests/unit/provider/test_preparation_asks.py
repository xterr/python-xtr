"""Asking, on a request, for the provider of a pending sign-in to be prepared."""

from __future__ import annotations

from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.sign_in import a_first_factor_token, a_request
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.provider._preparation_asks import (
    AskedPreparation,
    ask_for_preparation,
    take_asked_preparation,
)


def _pending() -> TwoFactorToken:
    return TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)


def test_an_ask_travels_on_the_requests_state() -> None:
    bag: dict[str, object] = {}
    pending = _pending()
    request = a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)

    ask_for_preparation(request, pending)

    assert take_asked_preparation(bag) == AskedPreparation(pending, "default")


def test_an_ask_carries_the_realm_of_the_firewall_asking() -> None:
    bag: dict[str, object] = {}
    pending = _pending()
    request = a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)

    ask_for_preparation(request, pending, "staff")

    assert take_asked_preparation(bag) == AskedPreparation(pending, "staff")


def test_an_ask_is_taken_once() -> None:
    bag: dict[str, object] = {}
    request = a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)
    ask_for_preparation(request, _pending())
    _ = take_asked_preparation(bag)

    assert take_asked_preparation(bag) is None


def test_a_request_asking_nothing_has_nothing_to_take() -> None:
    assert take_asked_preparation({}) is None


def test_a_request_with_no_state_asks_nothing() -> None:
    request = a_request()

    ask_for_preparation(request, _pending())

    assert request.get_attribute(SecurityRequestAttributes.STATE_BAG) is None
