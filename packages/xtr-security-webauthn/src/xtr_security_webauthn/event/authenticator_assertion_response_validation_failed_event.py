"""A sign-in's response that a step refused."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_webauthn.exception.webauthn_error import WebauthnError
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential
    from xtr_security_webauthn.public_key_credential_request_options import (
        PublicKeyCredentialRequestOptions,
    )

__all__ = ["AuthenticatorAssertionResponseValidationFailedEvent"]


@final
@dataclass(frozen=True, slots=True)
class AuthenticatorAssertionResponseValidationFailedEvent(Event):
    """Announces that a sign-in's response was refused, and which step refused it.

    The client is answered with the family's generic message; the error,
    whose message names the step, travels here and in the log.

    Attributes:
        credential: The credential the browser posted.
        options: The options the sign-in was started with.
        record: The record the response was checked against.
        error: The refusal.
    """

    credential: PublicKeyCredential
    options: PublicKeyCredentialRequestOptions
    record: CredentialRecordInterface
    error: WebauthnError

    def get_credential(self) -> PublicKeyCredential:
        """Return the credential the browser posted."""
        return self.credential

    def get_options(self) -> PublicKeyCredentialRequestOptions:
        """Return the options the sign-in was started with."""
        return self.options

    def get_record(self) -> CredentialRecordInterface:
        """Return the record the response was checked against."""
        return self.record

    def get_error(self) -> WebauthnError:
        """Return the refusal."""
        return self.error
