"""A sign-in's response that a step refused."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.unit.event._events import CREDENTIAL, ERROR, RECORD, REQUEST
from xtr_security_webauthn.event import AuthenticatorAssertionResponseValidationFailedEvent


def test_it_is_an_event() -> None:
    assert issubclass(AuthenticatorAssertionResponseValidationFailedEvent, Event)


def test_it_carries_the_credential_the_options_the_record_and_the_refusal() -> None:
    event = AuthenticatorAssertionResponseValidationFailedEvent(CREDENTIAL, REQUEST, RECORD, ERROR)

    assert event.get_credential() is CREDENTIAL
    assert event.get_options() is REQUEST
    assert event.get_record() is RECORD
    assert event.get_error() is ERROR
