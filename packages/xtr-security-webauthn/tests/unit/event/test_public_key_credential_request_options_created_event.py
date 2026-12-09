"""A sign-in's options, made and about to be handed to the browser."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.unit.event._events import REQUEST
from xtr_security_webauthn.event import PublicKeyCredentialRequestOptionsCreatedEvent


def test_it_is_an_event() -> None:
    assert issubclass(PublicKeyCredentialRequestOptionsCreatedEvent, Event)


def test_it_carries_the_options_made() -> None:
    assert PublicKeyCredentialRequestOptionsCreatedEvent(REQUEST).get_options() is REQUEST
