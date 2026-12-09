"""A registration's options, made and about to be handed to the browser."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.unit.event._events import CREATION
from xtr_security_webauthn.event import PublicKeyCredentialCreationOptionsCreatedEvent


def test_it_is_an_event() -> None:
    assert issubclass(PublicKeyCredentialCreationOptionsCreatedEvent, Event)


def test_it_carries_the_options_made() -> None:
    assert PublicKeyCredentialCreationOptionsCreatedEvent(CREATION).get_options() is CREATION
