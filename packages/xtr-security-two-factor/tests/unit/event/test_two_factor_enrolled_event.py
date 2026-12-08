"""The event announcing that a user enrolled a second factor."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.support.sign_in import a_user
from xtr_security_two_factor.event.two_factor_enrolled_event import TwoFactorEnrolledEvent


def test_it_tells_the_user_the_realm_and_the_factor() -> None:
    user = a_user()
    event = TwoFactorEnrolledEvent(user, "staff", "totp")

    assert (event.get_user(), event.get_realm(), event.get_provider()) == (user, "staff", "totp")
    assert event.get_replaced_recipient() is None
    assert isinstance(event, Event)


def test_it_names_the_address_a_replacement_took_away() -> None:
    event = TwoFactorEnrolledEvent(a_user(), "default", "email", replaced_recipient="a@b.c")

    assert event.get_replaced_recipient() == "a@b.c"
