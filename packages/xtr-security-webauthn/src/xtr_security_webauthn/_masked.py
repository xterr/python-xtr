"""A credential id or a user handle as a log may show it."""

from __future__ import annotations

from typing import Final

from xtr_security_webauthn._base64url import base64url

__all__ = ["masked"]

_SHOWN: Final = 6
"""How many base64url characters of the value a log shows: enough to tell two apart."""


def masked(value: bytes) -> str:
    """Return the first six base64url characters of ``value`` and its length in bytes.

    A credential id is what a client posts to sign in, and a user handle is
    what a usernameless sign-in names its user by; a log written whole would
    hand either to anyone who reads it. Six characters — 36 bits — still tell
    two values in one incident apart, and the length tells a decoy shape from a
    real one.
    """
    return f"{base64url(value)[:_SHOWN]}...({len(value)} bytes)"
