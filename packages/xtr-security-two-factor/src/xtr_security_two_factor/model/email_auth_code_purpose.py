"""What an emailed code was sent for."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["EmailAuthCodePurpose"]


@unique
class EmailAuthCodePurpose(StrEnum):
    """Why a code was sent: to finish a sign-in, or to prove an address being enrolled.

    Kept apart so that neither stands in for the other: a code sent to prove a
    new address never finishes a sign-in, and one sent for a sign-in never
    proves an address. Each is the text it is stored as.
    """

    SIGN_IN = "sign_in"
    """Sent to the confirmed address, to finish a sign-in."""

    ENROLLMENT = "enrollment"
    """Sent to an address being enrolled, to prove the user reads it."""
