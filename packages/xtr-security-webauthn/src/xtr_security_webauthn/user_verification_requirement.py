"""Whether the authenticator must check who holds it."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["UserVerificationRequirement"]


@unique
class UserVerificationRequirement(StrEnum):
    """Whether a ceremony asks the authenticator to verify its user — a PIN, a fingerprint, a face.

    A verified user makes a passkey two factors at once: something held and
    something known or been. ``preferred`` asks for it where the authenticator
    can and takes the response either way; the flags the response carries say
    which it was.
    """

    REQUIRED = "required"
    """The response is refused unless the user was verified."""

    PREFERRED = "preferred"
    """Verify where the authenticator can; take the response either way."""

    DISCOURAGED = "discouraged"
    """Do not ask the user to verify, a test of presence being enough."""
