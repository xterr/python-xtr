"""A credential id is no longer than WebAuthn allows."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["MAX_CREDENTIAL_ID_LENGTH", "CheckCredentialId"]

MAX_CREDENTIAL_ID_LENGTH: Final = 1023
"""The most bytes a credential id may have."""


@final
class CheckCredentialId:
    """Refuses a credential id longer than WebAuthn's 1023 bytes."""

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse an attested credential id over 1023 bytes.

        Raises:
            AuthenticatorResponseVerificationError: When it is longer, or no
                credential was attested.
        """
        attested = context.authenticator_data.attested_credential_data
        if attested is None:
            raise AuthenticatorResponseVerificationError("The registration attests no credential.")
        if len(attested.credential_id) > MAX_CREDENTIAL_ID_LENGTH:
            raise AuthenticatorResponseVerificationError(
                f"A credential id has {MAX_CREDENTIAL_ID_LENGTH} bytes at most."
            )
