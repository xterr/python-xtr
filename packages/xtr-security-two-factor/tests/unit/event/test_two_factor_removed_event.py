"""The event announcing that a user removed a second factor."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.support.sign_in import a_user
from xtr_security_two_factor.event.two_factor_removed_event import TwoFactorRemovedEvent


def test_it_tells_the_user_the_realm_and_the_factor() -> None:
    user = a_user()
    event = TwoFactorRemovedEvent(user, "staff", "totp")

    assert (event.get_user(), event.get_realm(), event.get_provider()) == (user, "staff", "totp")
    assert event.get_removed_recipient() is None
    assert isinstance(event, Event)


def test_it_names_the_address_removed() -> None:
    event = TwoFactorRemovedEvent(a_user(), "default", "email", removed_recipient="a@b.c")

    assert event.get_removed_recipient() == "a@b.c"
