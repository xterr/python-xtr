"""The assertion's signature verifies against the stored key, over the bytes the browser sent."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from ._assertion_signature_verifier import AssertionSignatureVerifier
    from .ceremony_context import CeremonyContext

__all__ = ["CheckSignature"]


@final
class CheckSignature:
    """Refuses an assertion whose signature does not verify against the stored public key.

    The signed data is the authenticator data followed by the SHA-256 of the
    client data, both taken from the bytes the browser sent — never rebuilt
    from a parsed copy, which could serialise differently.

    The passkey sign-in checks the signature once early as well, so that every
    refusal of a credential id does the same work; that early check never
    replaces this step, which is WebAuthn's and stays in the ceremony.
    """

    __slots__ = ("_verifier",)

    def __init__(self, verifier: AssertionSignatureVerifier) -> None:
        """Check signatures with ``verifier``."""
        self._verifier: AssertionSignatureVerifier = verifier

    def process(self, context: CeremonyContext) -> None:
        """Refuse a signature that does not verify.

        Raises:
            AuthenticatorResponseVerificationError: When it does not, or the
                stored key cannot check one.
        """
        response = context.assertion_response()
        signed_data = response.authenticator_data + context.client_data_hash()
        # WebAuthn's own check: the sign-in's early one, made for equal work on
        # every refusal, does not stand in for it.
        if not self._verifier.verify(
            context.stored_record().get_public_key(), signed_data, response.signature
        ):
            raise AuthenticatorResponseVerificationError("The signature does not verify.")
