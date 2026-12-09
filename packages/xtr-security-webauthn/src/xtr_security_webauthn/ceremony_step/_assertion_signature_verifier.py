"""The one check of an assertion's signature, shared by a sign-in's early check and its ceremony."""

from __future__ import annotations

from typing import final

from xtr_security_webauthn._fido2 import verify_signature

__all__ = ["AssertionSignatureVerifier"]


@final
class AssertionSignatureVerifier:
    """Tells whether a signature is the credential's over the signed data.

    Internal: built where the steps are built and handed to whatever checks a
    signature, never registered for a container to hand out or replace —
    whatever this answers decides who signs in.

    A malformed signature — bad DER, a wrong length, a point off the key's
    curve, a signature of another algorithm — answers ``False`` like any
    other that does not verify, so every rejected signature takes one path; a
    key that cannot check a signature at all is the generic authentication
    error, never a server error.
    """

    __slots__ = ()

    def verify(self, public_key: bytes, signed_data: bytes, signature: bytes) -> bool:
        """Tell whether ``signature`` verifies over ``signed_data`` against ``public_key``.

        Args:
            public_key: The credential's public key, a CBOR-encoded COSE key.
            signed_data: The authenticator data followed by the SHA-256 of the
                client data, both as the browser sent them.
            signature: The signature the assertion carried.

        Raises:
            AuthenticatorResponseVerificationError: When the key does not parse
                or cannot check a signature.
        """
        return verify_signature(public_key, signed_data, signature)
