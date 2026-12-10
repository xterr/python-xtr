"""The credential id posted is the one the authenticator attested."""

from __future__ import annotations

import hmac
from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckCredentialIdMatchesAttestedData"]


@final
class CheckCredentialIdMatchesAttestedData:
    """Refuses a registration posting another credential id than the one attested.

    The record is stored under the id the authenticator signed for, inside the
    attested credential data; a ``rawId`` that differs is a client — or
    someone in its place — naming a credential the authenticator never made.
    """

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse a raw id other than the attested credential id.

        Raises:
            AuthenticatorResponseVerificationError: When it differs, or no
                credential was attested.
        """
        attested = context.authenticator_data.attested_credential_data
        if attested is None:
            raise AuthenticatorResponseVerificationError("The registration attests no credential.")
        if not hmac.compare_digest(context.credential.raw_id, attested.credential_id):
            raise AuthenticatorResponseVerificationError(
                "The credential id posted is not the one attested."
            )
