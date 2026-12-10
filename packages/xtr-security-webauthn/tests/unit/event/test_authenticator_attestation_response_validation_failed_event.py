"""A registration's response that a step refused."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.unit.event._events import CREATION, CREDENTIAL, ERROR
from xtr_security_webauthn.event import AuthenticatorAttestationResponseValidationFailedEvent


def test_it_is_an_event() -> None:
    assert issubclass(AuthenticatorAttestationResponseValidationFailedEvent, Event)


def test_it_carries_the_credential_the_options_and_the_refusal() -> None:
    event = AuthenticatorAttestationResponseValidationFailedEvent(CREDENTIAL, CREATION, ERROR)

    assert event.get_credential() is CREDENTIAL
    assert event.get_options() is CREATION
    assert event.get_error() is ERROR
