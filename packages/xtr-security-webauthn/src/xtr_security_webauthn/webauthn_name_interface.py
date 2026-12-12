"""What a user class implements to give the passkey a username of its own."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["WebauthnNameInterface"]


@runtime_checkable
class WebauthnNameInterface(Protocol):
    """A user that says which username the passkey picker shows for it.

    The passkey picker lists each passkey under a username line, saved with the
    passkey: without this, the user's identifier — what they sign in with — is
    that line. An application whose identifier is no name a person recognises
    (an opaque id, a number) implements it on its own user class to show one;
    nothing is registered, and a user answering an empty or blank name is shown
    its identifier.
    """

    def get_webauthn_name(self) -> str:
        """Return the username line the passkey picker shows for the user's passkeys."""
        ...
