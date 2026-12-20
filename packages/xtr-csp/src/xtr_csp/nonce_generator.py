"""Mints the one-time values a page's inline scripts and styles are allowed by."""

from __future__ import annotations

import base64
import secrets
from typing import Final, final

__all__ = ["NonceGenerator"]

_BYTES: Final = 16


@final
class NonceGenerator:
    """Returns a fresh nonce on every call: 128 random bits, in URL-safe base64.

    A nonce only protects a page while an attacker cannot guess it, hence the
    cryptographic randomness. The padding is dropped: it carries nothing, and
    a value with no ``=`` reads the same in a header, an attribute and a URL.
    """

    __slots__ = ()

    def generate(self) -> str:
        """Return a fresh nonce."""
        return base64.urlsafe_b64encode(secrets.token_bytes(_BYTES)).rstrip(b"=").decode()
