"""Keeping a first factor that left a second step pending from passing as a sign-in."""

from __future__ import annotations

import pytest
from xtr_event_dispatcher import EventDispatcher
from xtr_security_core.event.authentication_success_event import AuthenticationSuccessEvent

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.event_listener.authentication_success_event_suppressor import (
    PRIORITY,
    AuthenticationSuccessEventSuppressor,
)


def _pending() -> TwoFactorToken:
    """Return a pending step over a password's token."""
    return TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)


def test_it_listens_just_below_the_account_check() -> None:
    assert AuthenticationSuccessEventSuppressor.get_subscribed_events() == {
        AuthenticationSuccessEvent: ("on_login", 255),
    }


def test_a_pending_token_stops_the_event() -> None:
    event = AuthenticationSuccessEvent(_pending())

    AuthenticationSuccessEventSuppressor().on_login(event)

    assert event.is_propagation_stopped()


def test_a_finished_sign_in_goes_on() -> None:
    event = AuthenticationSuccessEvent(a_first_factor_token())

    AuthenticationSuccessEventSuppressor().on_login(event)

    assert not event.is_propagation_stopped()


@pytest.mark.anyio
async def test_the_account_check_still_hears_a_pending_token_and_nothing_after_it_does() -> None:
    heard: list[str] = []

    def account_check(event: AuthenticationSuccessEvent) -> None:
        del event
        heard.append("account check")

    def audit(event: AuthenticationSuccessEvent) -> None:
        del event
        heard.append("audit")

    dispatcher = EventDispatcher()
    dispatcher.add_listener(AuthenticationSuccessEvent, account_check, PRIORITY + 1)
    dispatcher.add_listener(AuthenticationSuccessEvent, audit)
    dispatcher.add_subscriber(AuthenticationSuccessEventSuppressor())

    _ = await dispatcher.dispatch(AuthenticationSuccessEvent(_pending()))

    assert heard == ["account check"]
