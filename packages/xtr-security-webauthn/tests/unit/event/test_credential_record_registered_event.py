"""A passkey registered for a user."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event
from xtr_security_core.user.in_memory_user import InMemoryUser

from tests.unit.event._events import RECORD
from xtr_security_webauthn.event.credential_record_registered_event import (
    CredentialRecordRegisteredEvent,
)


def test_it_is_an_event() -> None:
    assert issubclass(CredentialRecordRegisteredEvent, Event)


def test_it_carries_the_user_the_realm_and_the_record() -> None:
    user = InMemoryUser("ada")
    event = CredentialRecordRegisteredEvent(user, "staff", RECORD)

    assert event.get_user() is user
    assert event.get_realm() == "staff"
    assert event.get_record() is RECORD
