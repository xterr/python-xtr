"""The names the two-factor events are dispatched under."""

from __future__ import annotations

import pytest
from xtr_event_dispatcher_contracts import Event, event_name_of

import xtr_security_two_factor.event as event_package
from xtr_security_two_factor.event import (
    BackupCodeConsumedEvent,
    EmailCodeSentEvent,
    TrustedDeviceAddedEvent,
    TrustedDeviceTheftEvent,
    TwoFactorAuthenticationAttemptEvent,
    TwoFactorAuthenticationCompleteEvent,
    TwoFactorAuthenticationFailureEvent,
    TwoFactorAuthenticationFormEvent,
    TwoFactorAuthenticationRequiredEvent,
    TwoFactorAuthenticationSkippedEvent,
    TwoFactorAuthenticationSuccessEvent,
    TwoFactorCodeCheckEvent,
    TwoFactorCodeInvalidEvent,
    TwoFactorCodeReusedEvent,
    TwoFactorCodeValidEvent,
    TwoFactorEnrolledEvent,
    TwoFactorRemovedEvent,
)
from xtr_security_two_factor.two_factor_authentication_events import (
    TwoFactorAuthenticationEvents,
)

_NAMED: list[tuple[str, type[Event]]] = [
    (TwoFactorAuthenticationEvents.REQUIRE, TwoFactorAuthenticationRequiredEvent),
    (TwoFactorAuthenticationEvents.FORM, TwoFactorAuthenticationFormEvent),
    (TwoFactorAuthenticationEvents.ATTEMPT, TwoFactorAuthenticationAttemptEvent),
    (TwoFactorAuthenticationEvents.SUCCESS, TwoFactorAuthenticationSuccessEvent),
    (TwoFactorAuthenticationEvents.FAILURE, TwoFactorAuthenticationFailureEvent),
    (TwoFactorAuthenticationEvents.COMPLETE, TwoFactorAuthenticationCompleteEvent),
    (TwoFactorAuthenticationEvents.SKIPPED, TwoFactorAuthenticationSkippedEvent),
    (TwoFactorAuthenticationEvents.CHECK, TwoFactorCodeCheckEvent),
    (TwoFactorAuthenticationEvents.CODE_VALID, TwoFactorCodeValidEvent),
    (TwoFactorAuthenticationEvents.CODE_INVALID, TwoFactorCodeInvalidEvent),
    (TwoFactorAuthenticationEvents.CODE_REUSED, TwoFactorCodeReusedEvent),
    (TwoFactorAuthenticationEvents.BACKUP_CODE_CONSUMED, BackupCodeConsumedEvent),
    (TwoFactorAuthenticationEvents.TRUSTED_DEVICE_ADDED, TrustedDeviceAddedEvent),
    (TwoFactorAuthenticationEvents.TRUSTED_DEVICE_THEFT, TrustedDeviceTheftEvent),
    (TwoFactorAuthenticationEvents.EMAIL_CODE_SENT, EmailCodeSentEvent),
    (TwoFactorAuthenticationEvents.ENROLLED, TwoFactorEnrolledEvent),
    (TwoFactorAuthenticationEvents.REMOVED, TwoFactorRemovedEvent),
]


@pytest.mark.parametrize(("name", "event_class"), _NAMED, ids=[name for name, _ in _NAMED])
def test_each_name_is_the_one_its_event_class_is_dispatched_under(
    name: str,
    event_class: type[Event],
) -> None:
    assert name == event_name_of(event_class)


def test_no_two_events_share_a_name() -> None:
    names = [name for name, _ in _NAMED]

    assert len(set(names)) == len(names)


def test_every_event_the_package_announces_has_a_name() -> None:
    announced = {
        getattr(event_package, name)
        for name in event_package.__all__
        if name not in {"TwoFactorAuthenticationEvent", "TwoFactorCodeEvent"}
    }

    assert announced == {event_class for _, event_class in _NAMED}
