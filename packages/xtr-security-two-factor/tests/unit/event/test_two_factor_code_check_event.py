"""A code about to be handed to the provider that checks it."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import event_name_of

from tests.support.sign_in import a_user
from xtr_security_two_factor.event.two_factor_code_check_event import TwoFactorCodeCheckEvent
from xtr_security_two_factor.event.two_factor_code_event import TwoFactorCodeEvent


def test_it_is_a_two_factor_code_event() -> None:
    assert issubclass(TwoFactorCodeCheckEvent, TwoFactorCodeEvent)


def test_it_is_dispatched_under_a_name_of_its_own() -> None:
    shared = event_name_of(TwoFactorCodeEvent)

    assert event_name_of(TwoFactorCodeCheckEvent) != shared


def test_it_carries_the_code_and_who_submitted_it() -> None:
    user = a_user()

    event = TwoFactorCodeCheckEvent(user, "123456", "main")

    assert event.get_user() is user
    assert event.get_code() == "123456"
    assert event.get_firewall_name() == "main"
