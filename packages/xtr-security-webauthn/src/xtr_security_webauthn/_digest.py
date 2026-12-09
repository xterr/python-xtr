"""The digest a credential id is found by, and a challenge is remembered as."""

from __future__ import annotations

import hashlib

from xtr_security_webauthn._base64url import base64url

__all__ = ["digest"]


def digest(value: bytes) -> str:
    """Return the SHA-256 of ``value``, as unpadded base64url: always 43 characters.

    A credential id may be up to 1023 bytes, more than some databases index;
    its digest is a key every one does, so a store finds a record by it. A
    challenge accepted is remembered the same way: the record keeps no
    challenge, only what tells a second use of it apart.
    """
    return base64url(hashlib.sha256(value).digest())
