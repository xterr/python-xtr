"""A browser trusted to skip the second step for a while."""

from __future__ import annotations

from xtr_event_dispatcher_contracts import Event

from tests.support.sign_in import a_request, a_user
from xtr_security_two_factor.event.trusted_device_added_event import TrustedDeviceAddedEvent


def test_it_is_an_event_a_listener_can_stop() -> None:
    assert issubclass(TrustedDeviceAddedEvent, Event)


def test_it_carries_the_request_the_user_and_the_firewall() -> None:
    request = a_request("/2fa_check")
    user = a_user()

    event = TrustedDeviceAddedEvent(request, user, "main")

    assert event.get_request() is request
    assert event.get_user() is user
    assert event.get_firewall_name() == "main"
