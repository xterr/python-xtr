"""The base of the events announced around one firewall's second sign-in step."""

from __future__ import annotations

import dataclasses

import pytest
from xtr_event_dispatcher_contracts import Event

from tests.support.sign_in import a_first_factor_token, a_request
from xtr_security_two_factor.event.two_factor_authentication_event import (
    TwoFactorAuthenticationEvent,
)


def _assign(event: object, name: str, value: object) -> None:
    """Assign through the runtime, the way a listener ignoring the types would."""
    setattr(event, name, value)


def test_it_is_an_event_a_listener_can_stop() -> None:
    assert issubclass(TwoFactorAuthenticationEvent, Event)


def test_it_carries_the_request_the_token_and_the_firewall() -> None:
    request = a_request()
    token = a_first_factor_token()

    event = TwoFactorAuthenticationEvent(request, token, "main")

    assert event.get_request() is request
    assert event.get_token() is token
    assert event.get_firewall_name() == "main"


def test_what_it_carries_cannot_be_changed() -> None:
    event = TwoFactorAuthenticationEvent(a_request(), a_first_factor_token(), "main")

    with pytest.raises(dataclasses.FrozenInstanceError):
        _assign(event, "firewall_name", "admin")


def test_a_listener_can_still_stop_it() -> None:
    event = TwoFactorAuthenticationEvent(a_request(), a_first_factor_token(), "main")

    event.stop_propagation()

    assert event.is_propagation_stopped()
