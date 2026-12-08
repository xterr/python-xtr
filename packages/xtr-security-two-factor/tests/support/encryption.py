"""Keys a test encrypts second factors' secrets under, written as an application writes them."""

from __future__ import annotations

import base64
from typing import TYPE_CHECKING, Final

from xtr_security_two_factor.encryption.aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from xtr_security_two_factor.totp._secret_binding import secret_binding

if TYPE_CHECKING:
    from xtr_security_two_factor.model.totp_credential_interface import TotpCredentialInterface

__all__ = ["KEY", "OTHER_KEY", "opened", "sealed"]


def _base64url(raw: bytes) -> str:
    """Return ``raw`` as unpadded base64url, the way a key is supplied."""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


KEY: Final = _base64url(bytes(range(32)))
"""A key of 32 bytes, as base64url — the one a test encrypts with."""

OTHER_KEY: Final = _base64url(bytes(range(32, 64)))
"""Another key of 32 bytes — the one a test rotates away from, or to."""


def sealed(secret: bytes, identifier: str = "totp-1", *, key: str = KEY) -> str:
    """Return ``secret`` encrypted under ``key`` for the enrolment ``identifier``, as stored."""
    return AesGcmSecretEncrypter([key]).encrypt(
        secret,
        associated_data=secret_binding(identifier),
    )


def opened(credential: TotpCredentialInterface, *, key: str = KEY) -> bytes:
    """Return the secret ``credential`` stores, read back under ``key``."""
    return AesGcmSecretEncrypter([key]).decrypt(
        credential.get_secret(),
        associated_data=secret_binding(credential.get_identifier()),
    )
