"""A registration's authenticator data carries the credential it made."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckHasAttestedCredentialData"]


@final
class CheckHasAttestedCredentialData:
    """Refuses a registration whose authenticator data carries no new credential."""

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse authenticator data without attested credential data.

        Raises:
            AuthenticatorResponseVerificationError: When it has none.
        """
        if context.authenticator_data.attested_credential_data is None:
            raise AuthenticatorResponseVerificationError("The registration attests no credential.")
