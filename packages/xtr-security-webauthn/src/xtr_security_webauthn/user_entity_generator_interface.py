"""What makes the entity of a user registering a first passkey."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface

__all__ = ["UserEntityGeneratorInterface"]


@runtime_checkable
class UserEntityGeneratorInterface(Protocol):
    """Makes the entity a user's first passkey is registered under, unsaved.

    Kept apart from the store, so a store of an application's own never has to
    know how a handle is made — and a generator of its own (a handle drawn
    from somewhere else) never has to know how one is kept. Whatever it makes,
    an entity carrying the placeholder handle is refused where it is stored.
    """

    def generate(self, realm: str, user_identifier: str, display_name: str) -> UserEntityInterface:
        """Return a new entity of ``user_identifier`` in ``realm``, shown as ``display_name``."""
        ...
