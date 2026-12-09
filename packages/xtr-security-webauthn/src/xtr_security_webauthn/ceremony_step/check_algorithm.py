"""The new credential's key uses an algorithm the options offered."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn._fido2 import public_key_algorithm
from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.public_key_credential_creation_options import (
    PublicKeyCredentialCreationOptions,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckAlgorithm"]


@final
class CheckAlgorithm:
    """Refuses a new key of an algorithm the registration's options did not offer.

    The offered algorithms are the configured ones, so a key the package was
    never set to accept — a deprecated hash, an algorithm a library knows but
    the application does not trust — is refused at registration.
    """

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse the attested key's algorithm unless the options offered it.

        Raises:
            AuthenticatorResponseVerificationError: When they did not, or no key
                was attested.
        """
        options = context.options
        attested = context.authenticator_data.attested_credential_data
        if not isinstance(options, PublicKeyCredentialCreationOptions) or attested is None:
            raise AuthenticatorResponseVerificationError("No new key to check the algorithm of.")
        # The attested key's own algorithm: the client's publicKeyAlgorithm is unauthenticated.
        algorithm = public_key_algorithm(attested.public_key)
        if algorithm not in {parameters.alg for parameters in options.pub_key_cred_params}:
            raise AuthenticatorResponseVerificationError(
                f"The key's algorithm {algorithm} was not offered."
            )
