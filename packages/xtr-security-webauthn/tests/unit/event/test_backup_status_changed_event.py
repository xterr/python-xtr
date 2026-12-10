"""A passkey that became synced, or stopped being synced."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.unit.event._events import RECORD
from xtr_security_webauthn.event.backup_status_changed_event import BackupStatusChangedEvent


def test_it_is_an_event() -> None:
    assert issubclass(BackupStatusChangedEvent, Event)


def test_it_carries_the_record_and_both_states() -> None:
    event = BackupStatusChangedEvent(RECORD, previous=False, current=True)

    assert event.get_record() is RECORD
    assert event.get_previous() is False
    assert event.get_current() is True
