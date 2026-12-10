"""The authenticator data is bound to the relying party the options name."""

from __future__ import annotations

import hashlib
import hmac
from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckRelyingPartyIdHash"]


@final
class CheckRelyingPartyIdHash:
    """Refuses authenticator data bound to another relying party than the options name.

    The authenticator signs the SHA-256 of the relying party id the credential
    belongs to: a response made for another site carries another hash.
    """

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse a relying party id hash that is not the options' id's.

        Raises:
            AuthenticatorResponseVerificationError: When it is another, or the
                options name no relying party.
        """
        rp_id = context.rp_id
        if rp_id is None:
            raise AuthenticatorResponseVerificationError("The options name no relying party.")
        expected = hashlib.sha256(rp_id.encode()).digest()
        if not hmac.compare_digest(context.authenticator_data.rp_id_hash, expected):
            raise AuthenticatorResponseVerificationError(
                "The authenticator data is bound to another relying party."
            )
