"""A registration's response that passed every step."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential
    from xtr_security_webauthn.public_key_credential_creation_options import (
        PublicKeyCredentialCreationOptions,
    )

__all__ = ["AuthenticatorAttestationResponseValidationSucceededEvent"]


@final
@dataclass(frozen=True, slots=True)
class AuthenticatorAttestationResponseValidationSucceededEvent(Event):
    """Announces that a registration's response passed every step, and the record it made.

    The record is not stored yet: whoever registers the passkey stores it.

    Attributes:
        credential: The credential the browser posted.
        options: The options the registration was started with.
        record: The record made of it.
    """

    credential: PublicKeyCredential
    options: PublicKeyCredentialCreationOptions
    record: CredentialRecordInterface

    def get_credential(self) -> PublicKeyCredential:
        """Return the credential the browser posted."""
        return self.credential

    def get_options(self) -> PublicKeyCredentialCreationOptions:
        """Return the options the registration was started with."""
        return self.options

    def get_record(self) -> CredentialRecordInterface:
        """Return the record made of the response."""
        return self.record
