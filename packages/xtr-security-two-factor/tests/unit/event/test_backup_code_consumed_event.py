"""A backup code spent to finish a second step."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.support.sign_in import a_user
from xtr_security_two_factor.event.backup_code_consumed_event import BackupCodeConsumedEvent


def test_it_is_an_event_a_listener_can_stop() -> None:
    assert issubclass(BackupCodeConsumedEvent, Event)


def test_it_carries_the_user_the_codes_left_and_the_firewall() -> None:
    user = a_user()

    event = BackupCodeConsumedEvent(user, 9, "main")

    assert event.get_user() is user
    assert event.get_remaining_codes() == 9
    assert event.get_firewall_name() == "main"
