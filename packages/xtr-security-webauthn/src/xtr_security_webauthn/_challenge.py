"""A challenge too short to be unguessable is no challenge."""

from __future__ import annotations

from typing import Final

from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

__all__ = ["MIN_CHALLENGE_LENGTH", "check_challenge"]

MIN_CHALLENGE_LENGTH: Final = 16
"""The fewest bytes a challenge may have: WebAuthn asks for 16 random bytes at least."""


def check_challenge(challenge: bytes, where: str) -> None:
    """Refuse a challenge shorter than 16 bytes, naming ``where`` it was found.

    A ceremony is bound to its challenge: one short enough to guess lets a
    response signed for an earlier ceremony answer a later one.

    Raises:
        InvalidDataError: When the challenge is shorter than 16 bytes.
    """
    if len(challenge) < MIN_CHALLENGE_LENGTH:
        raise InvalidDataError(
            f"The challenge of {where} has {MIN_CHALLENGE_LENGTH} bytes at least; "
            f"this one has {len(challenge)}."
        )
