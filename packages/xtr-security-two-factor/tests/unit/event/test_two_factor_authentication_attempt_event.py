"""A code submitted, before it is checked."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import event_name_of

from tests.support.sign_in import a_first_factor_token, a_request
from xtr_security_two_factor.event.two_factor_authentication_attempt_event import (
    TwoFactorAuthenticationAttemptEvent,
)
from xtr_security_two_factor.event.two_factor_authentication_event import (
    TwoFactorAuthenticationEvent,
)


def test_it_is_a_two_factor_authentication_event() -> None:
    assert issubclass(TwoFactorAuthenticationAttemptEvent, TwoFactorAuthenticationEvent)


def test_it_is_dispatched_under_a_name_of_its_own() -> None:
    shared = event_name_of(TwoFactorAuthenticationEvent)

    assert event_name_of(TwoFactorAuthenticationAttemptEvent) != shared


def test_it_carries_what_the_step_ran_with() -> None:
    request = a_request()
    token = a_first_factor_token()

    event = TwoFactorAuthenticationAttemptEvent(request, token, "main")

    assert event.get_request() is request
    assert event.get_token() is token
    assert event.get_firewall_name() == "main"
