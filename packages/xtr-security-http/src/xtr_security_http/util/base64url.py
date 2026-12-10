"""Base64url text written without padding, and read back strictly.

A binary value the family carries as text — a challenge a browser echoes,
a credential id a page posts, an encryption key an application mints —
travels as base64url without padding (RFC 4648, section 5). A lenient
decoder drops characters outside the alphabet it decodes, so text no
encoder here wrote, a ``+`` or a ``/`` of plain base64 among them, could
read as other bytes than it shows. So the text is matched against the
alphabet in full before it is decoded, and anything else is no base64url
at all.
"""

from __future__ import annotations

import base64
import binascii
import re
from typing import Final

__all__ = ["BASE64URL", "base64url", "decoded_base64url"]

BASE64URL: Final = re.compile(r"[A-Za-z0-9_-]+={0,2}")
"""Base64url as RFC 4648 section 5 writes it, padding optional: matched in full."""


def base64url(data: bytes) -> str:
    """Return ``data`` as base64url text without padding."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def decoded_base64url(text: str) -> bytes | None:
    """Return the bytes ``text`` is the base64url of, padded or not; ``None`` when it is none.

    Only the canonical spelling reads (RFC 4648, section 3.5): text holding
    any character outside the alphabet, a length no encoding has, padding that
    does not close a full quantum, or trailing pad bits other than zero, is
    none.
    """
    if BASE64URL.fullmatch(text) is None:
        return None
    try:
        decoded = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except binascii.Error, ValueError:
        return None
    if base64.urlsafe_b64encode(decoded).rstrip(b"=").decode("ascii") != text.rstrip("="):
        return None
    if "=" in text and len(text) % 4 != 0:
        return None
    return decoded
