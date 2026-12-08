"""Codes an authenticator app shows, computed the way the app computes them.

A test proving a code right needs the code the app would show at a given
instant; this computes it on the cryptography package's own RFC 6238
implementation, apart from the authenticator under test.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.twofactor.totp import TOTP

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["SECRET", "code_at"]

#: The secret the tests enrol an app with: RFC 6238's SHA-1 seed.
SECRET: Final = b"12345678901234567890"

_HASHES: Final = {"sha1": hashes.SHA1, "sha256": hashes.SHA256, "sha512": hashes.SHA512}


def code_at(
    instant: datetime,
    secret: bytes = SECRET,
    *,
    digits: int = 6,
    algorithm: str = "sha1",
    period: int = 30,
) -> str:
    """Return the code an app enrolled with ``secret`` shows at ``instant``."""
    totp = TOTP(secret, digits, _HASHES[algorithm](), period)
    return totp.generate(int(instant.timestamp())).decode("ascii")
