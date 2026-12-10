"""A sign-in's response that passed every step."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.unit.event._events import CREDENTIAL, RECORD, REQUEST, RESULT
from xtr_security_webauthn.event import AuthenticatorAssertionResponseValidationSucceededEvent


def test_it_is_an_event() -> None:
    assert issubclass(AuthenticatorAssertionResponseValidationSucceededEvent, Event)


def test_it_carries_the_credential_the_options_the_record_and_the_result() -> None:
    event = AuthenticatorAssertionResponseValidationSucceededEvent(
        CREDENTIAL, REQUEST, RECORD, RESULT
    )

    assert event.get_credential() is CREDENTIAL
    assert event.get_options() is REQUEST
    assert event.get_record() is RECORD
    assert event.get_result() is RESULT
