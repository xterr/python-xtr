"""A sign-in names a credential the options allowed, when they named any."""

from __future__ import annotations

import hmac
from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.public_key_credential_request_options import (
    PublicKeyCredentialRequestOptions,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckAllowedCredentialList"]


@final
class CheckAllowedCredentialList:
    """Refuses a credential the options' allowed list does not name.

    A usernameless sign-in lists none, and any credential of the relying
    party may answer it.
    """

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse the credential unless the allowed list is empty or names it.

        Raises:
            AuthenticatorResponseVerificationError: When it is not listed.
        """
        options = context.options
        if not isinstance(options, PublicKeyCredentialRequestOptions):
            raise AuthenticatorResponseVerificationError(
                "A registration allows no credential list."
            )
        allowed = options.allow_credentials
        raw_id = context.credential.raw_id
        if allowed and not any(
            hmac.compare_digest(raw_id, descriptor.id) for descriptor in allowed
        ):
            raise AuthenticatorResponseVerificationError("The credential is not one allowed.")
