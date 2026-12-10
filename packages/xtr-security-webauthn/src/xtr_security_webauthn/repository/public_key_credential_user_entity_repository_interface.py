"""Where user entities are read and written, one per user and realm."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface

__all__ = ["PublicKeyCredentialUserEntityRepositoryInterface"]


@runtime_checkable
class PublicKeyCredentialUserEntityRepositoryInterface(Protocol):
    """Reads and writes the users passkeys sign in.

    A user has one entity per realm, and a handle belongs to one user: two
    first registrations of one user racing must leave one entity, so saving is
    one insert the store's unique keys decide.
    """

    async def find_one_by_user_identifier(
        self, realm: str, user_identifier: str
    ) -> UserEntityInterface | None:
        """Return the entity of ``user_identifier`` in ``realm``, or ``None``."""
        ...

    async def find_one_by_user_handle(self, user_handle: bytes) -> UserEntityInterface | None:
        """Return the entity whose passkeys carry ``user_handle``, or ``None``.

        The placeholder handle finds nothing: no store keeps an entity carrying it.
        """
        ...

    async def save_user_entity(self, user_entity: UserEntityInterface) -> bool:
        """Store ``user_entity``, new: one insert.

        Returns:
            Whether it was stored: ``False`` when an entity holds its user in
            its realm, or its handle, already.

        Raises:
            InvalidDataError: When it carries the placeholder handle, whatever
                its class.
        """
        ...

    async def remove_user_entity(self, user_entity: UserEntityInterface) -> None:
        """Forget ``user_entity``; forgetting one that is not stored is no error."""
        ...
