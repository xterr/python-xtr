"""What a sign-in's assertion proved, for the record and the token."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["AssertionResult"]


@final
@dataclass(frozen=True, slots=True)
class AssertionResult:
    """What a verified assertion said: the values the record takes, and the token carries.

    WebAuthn asks the relying party to update the credential record after a
    sign-in — its counter, its backup state, whether its user was ever
    verified; the sign-in also records whether the user was present and
    verified this time, which decides the proof it earns.

    Attributes:
        credential_id: The credential that signed.
        user_handle: The handle of the user it signed in.
        sign_count: The signature counter the assertion carried.
        user_present: Whether the user was present.
        user_verified: Whether the authenticator verified its user this time.
        backup_eligible: Whether the credential may be synced.
        backup_state: Whether the credential is synced now.
        uv_initialized: Whether the authenticator has ever verified its user
            for the credential, this time included.
    """

    credential_id: bytes
    user_handle: bytes
    sign_count: int
    user_present: bool
    user_verified: bool
    backup_eligible: bool
    backup_state: bool
    uv_initialized: bool
