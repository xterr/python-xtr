"""A registration's response that a step refused."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_webauthn.exception.webauthn_error import WebauthnError
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential
    from xtr_security_webauthn.public_key_credential_creation_options import (
        PublicKeyCredentialCreationOptions,
    )

__all__ = ["AuthenticatorAttestationResponseValidationFailedEvent"]


@final
@dataclass(frozen=True, slots=True)
class AuthenticatorAttestationResponseValidationFailedEvent(Event):
    """Announces that a registration's response was refused, and which step refused it.

    The client is told only that the registration failed; the error, whose
    message names the step, travels here and in the log.

    Attributes:
        credential: The credential the browser posted.
        options: The options the registration was started with.
        error: The refusal.
    """

    credential: PublicKeyCredential
    options: PublicKeyCredentialCreationOptions
    error: WebauthnError

    def get_credential(self) -> PublicKeyCredential:
        """Return the credential the browser posted."""
        return self.credential

    def get_options(self) -> PublicKeyCredentialCreationOptions:
        """Return the options the registration was started with."""
        return self.options

    def get_error(self) -> WebauthnError:
        """Return the refusal."""
        return self.error
