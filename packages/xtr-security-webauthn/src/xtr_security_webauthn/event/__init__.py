"""What the ceremonies announce.

A registration's response announces an
:class:`AuthenticatorAttestationResponseValidationSucceededEvent` or an
:class:`AuthenticatorAttestationResponseValidationFailedEvent`; a sign-in's an
:class:`AuthenticatorAssertionResponseValidationSucceededEvent` or an
:class:`AuthenticatorAssertionResponseValidationFailedEvent`, and a
:class:`BackupStatusChangedEvent` before its success when its passkey became
synced, or stopped being.
"""

from __future__ import annotations

from .authenticator_assertion_response_validation_failed_event import (
    AuthenticatorAssertionResponseValidationFailedEvent,
)
from .authenticator_assertion_response_validation_succeeded_event import (
    AuthenticatorAssertionResponseValidationSucceededEvent,
)
from .authenticator_attestation_response_validation_failed_event import (
    AuthenticatorAttestationResponseValidationFailedEvent,
)
from .authenticator_attestation_response_validation_succeeded_event import (
    AuthenticatorAttestationResponseValidationSucceededEvent,
)
from .backup_status_changed_event import BackupStatusChangedEvent

__all__ = [
    "AuthenticatorAssertionResponseValidationFailedEvent",
    "AuthenticatorAssertionResponseValidationSucceededEvent",
    "AuthenticatorAttestationResponseValidationFailedEvent",
    "AuthenticatorAttestationResponseValidationSucceededEvent",
    "BackupStatusChangedEvent",
]
