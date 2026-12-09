"""A passkey a user removed."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event
from xtr_security_core.user.in_memory_user import InMemoryUser

from tests.unit.event._events import RECORD
from xtr_security_webauthn.event.credential_record_removed_event import (
    CredentialRecordRemovedEvent,
)


def test_it_is_an_event() -> None:
    assert issubclass(CredentialRecordRemovedEvent, Event)


def test_it_carries_the_user_the_realm_the_record_and_whether_it_was_the_last() -> None:
    user = InMemoryUser("ada")
    event = CredentialRecordRemovedEvent(user, "staff", RECORD, last_passkey=True)

    assert event.get_user() is user
    assert event.get_realm() == "staff"
    assert event.get_record() is RECORD
    assert event.is_last_passkey()
