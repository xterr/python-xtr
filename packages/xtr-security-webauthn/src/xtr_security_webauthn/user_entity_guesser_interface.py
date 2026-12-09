"""What finds the entity a signed-in user registers a passkey under."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface
    from xtr_security_webauthn.public_key_credential_user_entity import (
        PublicKeyCredentialUserEntity,
    )

__all__ = ["UserEntityGuesserInterface"]


@runtime_checkable
class UserEntityGuesserInterface(Protocol):
    """Finds the entity a registration is made under, and says how the browser names the user.

    The one place a user's names on the wire are derived, so a registration's
    options and the data a page signals to the browser about a user's passkeys
    name the user alike — and as they are now, not as they were when the
    entity was made.
    """

    async def find_user_entity(self, realm: str, user: UserInterface) -> UserEntityInterface:
        """Return the entity of ``user`` in ``realm``: the one stored, or a new one, unsaved."""
        ...

    def public_key_credential_user_entity(
        self, user_entity: UserEntityInterface, user: UserInterface
    ) -> PublicKeyCredentialUserEntity:
        """Return ``user`` as the browser is told of them, under ``user_entity``'s handle."""
        ...
