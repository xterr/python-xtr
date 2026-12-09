"""A registration's response that passed every step."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.unit.event._events import CREATION, CREDENTIAL, RECORD
from xtr_security_webauthn.event import AuthenticatorAttestationResponseValidationSucceededEvent


def test_it_is_an_event() -> None:
    assert issubclass(AuthenticatorAttestationResponseValidationSucceededEvent, Event)


def test_it_carries_the_credential_the_options_and_the_record_made() -> None:
    event = AuthenticatorAttestationResponseValidationSucceededEvent(CREDENTIAL, CREATION, RECORD)

    assert event.get_credential() is CREDENTIAL
    assert event.get_options() is CREATION
    assert event.get_record() is RECORD
