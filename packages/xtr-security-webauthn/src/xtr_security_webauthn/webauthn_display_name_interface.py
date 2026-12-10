"""What a user class implements to name itself to the passkey."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["WebauthnDisplayNameInterface"]


@runtime_checkable
class WebauthnDisplayNameInterface(Protocol):
    """A user that says what the browser shows beside its passkeys.

    The browser shows a passkey's user by a display name: without this, the
    user's identifier — what they sign in with — is shown. An application's
    own user class implements it to show a friendlier name; nothing is
    registered, and a user answering an empty name is shown its identifier.
    """

    def get_webauthn_display_name(self) -> str:
        """Return the name the browser shows beside the user's passkeys."""
        ...
