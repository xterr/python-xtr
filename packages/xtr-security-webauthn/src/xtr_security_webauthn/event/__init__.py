"""What the ceremonies announce.

A registration's response announces an
:class:`AuthenticatorAttestationResponseValidationSucceededEvent` or an
:class:`AuthenticatorAttestationResponseValidationFailedEvent`; a sign-in's an
:class:`AuthenticatorAssertionResponseValidationSucceededEvent` or an
:class:`AuthenticatorAssertionResponseValidationFailedEvent`, and a
:class:`BackupStatusChangedEvent` before its success when its passkey became
synced, or stopped being.

The options of either ceremony are announced as they are made:
:class:`PublicKeyCredentialCreationOptionsCreatedEvent` and
:class:`PublicKeyCredentialRequestOptionsCreatedEvent`.

A passkey a signed-in user registers or removes is announced once stored or
gone: :class:`CredentialRecordRegisteredEvent` and
:class:`CredentialRecordRemovedEvent`.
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
from .credential_record_registered_event import CredentialRecordRegisteredEvent
from .credential_record_removed_event import CredentialRecordRemovedEvent
from .public_key_credential_creation_options_created_event import (
    PublicKeyCredentialCreationOptionsCreatedEvent,
)
from .public_key_credential_request_options_created_event import (
    PublicKeyCredentialRequestOptionsCreatedEvent,
)

__all__ = [
    "AuthenticatorAssertionResponseValidationFailedEvent",
    "AuthenticatorAssertionResponseValidationSucceededEvent",
    "AuthenticatorAttestationResponseValidationFailedEvent",
    "AuthenticatorAttestationResponseValidationSucceededEvent",
    "BackupStatusChangedEvent",
    "CredentialRecordRegisteredEvent",
    "CredentialRecordRemovedEvent",
    "PublicKeyCredentialCreationOptionsCreatedEvent",
    "PublicKeyCredentialRequestOptionsCreatedEvent",
]
