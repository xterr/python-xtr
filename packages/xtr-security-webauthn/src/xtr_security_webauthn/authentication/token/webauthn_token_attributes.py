"""The names of the marks a passkey sign-in leaves on its token."""

from __future__ import annotations

from typing import Final, final

__all__ = ["WebauthnTokenAttributes"]


@final
class WebauthnTokenAttributes:
    """One name per attribute a passkey sign-in sets on the ordinary token it creates.

    A passkey sign-in creates no token of its own: the token is the one every
    authenticator creates, and what the assertion proved rides on it under
    these names. A token's attributes travel with it into the session, so each
    is a plain value JSON keeps — the credential id as base64url text, the
    flags as booleans. The voters read them, and the list of a user's passkeys
    tells by the credential id which one this sign-in used.
    """

    CREDENTIAL_ID: Final[str] = "webauthn_credential_id"
    """The id of the passkey the sign-in used, base64url."""

    USER_HANDLE: Final[str] = "webauthn_user_handle"
    """The handle of the user the passkey belongs to, base64url."""

    USER_PRESENT: Final[str] = "webauthn_user_present"
    """Whether the authenticator tested the user's presence."""

    USER_VERIFIED: Final[str] = "webauthn_user_verified"
    """Whether the authenticator verified its user — a PIN, a fingerprint, a face."""

    BACKUP_ELIGIBLE: Final[str] = "webauthn_backup_eligible"
    """Whether the passkey may be synced to other devices."""

    BACKUP_STATE: Final[str] = "webauthn_backup_state"
    """Whether the passkey was synced when it signed in."""

    ALL: Final[tuple[str, ...]] = (
        CREDENTIAL_ID,
        USER_HANDLE,
        USER_PRESENT,
        USER_VERIFIED,
        BACKUP_ELIGIBLE,
        BACKUP_STATE,
    )
    """Every name, in the order above: what a sign-in copies from its passport."""
