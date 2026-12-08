"""The base of the events announced around a submitted code."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.support.sign_in import a_user
from xtr_security_two_factor.event.two_factor_code_event import TwoFactorCodeEvent


def test_it_is_an_event_a_listener_can_stop() -> None:
    assert issubclass(TwoFactorCodeEvent, Event)


def test_it_carries_the_user_the_code_and_the_firewall() -> None:
    user = a_user()

    event = TwoFactorCodeEvent(user, "123456", "main")

    assert event.get_user() is user
    assert event.get_code() == "123456"
    assert event.get_firewall_name() == "main"


def test_the_code_is_kept_out_of_its_text_form() -> None:
    event = TwoFactorCodeEvent(a_user(), "123456", "main")

    assert "123456" not in repr(event)
