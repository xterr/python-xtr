"""What a stored user entity answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_webauthn.public_key_credential_user_entity import (
        PublicKeyCredentialUserEntity,
    )

__all__ = ["UserEntityInterface"]


@runtime_checkable
class UserEntityInterface(Protocol):
    """The user a passkey signs in, as the relying party keeps them.

    A user gets one when they register a first passkey: an opaque handle the
    authenticator stores with every credential of theirs and returns on each
    sign-in, which is how a usernameless sign-in finds them again. The handle
    holds nothing personal; the user identifier beside it is what the
    firewall's user provider loads the user by, within the realm.
    """

    def get_user_handle(self) -> bytes:
        """Return the opaque handle the user's passkeys carry."""
        ...

    def get_realm(self) -> str:
        """Return the realm the user signs in to."""
        ...

    def get_user_identifier(self) -> str:
        """Return the identifier the firewall's user provider loads the user by."""
        ...

    def get_display_name(self) -> str:
        """Return the name the user was shown as when the entity was made."""
        ...

    def get_created_at(self) -> datetime:
        """Return when the user registered a first passkey."""
        ...

    def to_public_key_credential_user_entity(self) -> PublicKeyCredentialUserEntity:
        """Return the user as options name them to the browser."""
        ...
