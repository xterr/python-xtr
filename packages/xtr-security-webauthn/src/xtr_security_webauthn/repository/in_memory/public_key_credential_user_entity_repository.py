"""User entities kept in this process, one per user and realm."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, final, override

from xtr_security_webauthn._placeholders import refuse_placeholder_user_handle
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)

if TYPE_CHECKING:
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface

__all__ = ["PublicKeyCredentialUserEntityRepository"]


@final
class PublicKeyCredentialUserEntityRepository(PublicKeyCredentialUserEntityRepositoryInterface):
    """Holds the entities by handle, and by user and realm, for one process.

    For tests and single-process demonstrations. Every method runs under the
    store's one lock, so of two first registrations of one user racing, one
    entity is kept — the guarantee a unique key gives against a database.
    """

    __slots__ = ("_by_handle", "_by_user", "_lock")

    def __init__(self) -> None:
        """Hold no entity yet."""
        self._by_handle: dict[bytes, UserEntityInterface] = {}
        self._by_user: dict[tuple[str, str], UserEntityInterface] = {}
        self._lock = asyncio.Lock()

    @override
    def __repr__(self) -> str:
        """Name the type and how many entities are held, never whose."""
        return f"{type(self).__name__}(held={len(self._by_handle)})"

    @override
    async def find_one_by_user_identifier(
        self, realm: str, user_identifier: str
    ) -> UserEntityInterface | None:
        """Return the entity of ``user_identifier`` in ``realm``, or ``None``."""
        async with self._lock:
            return self._by_user.get((realm, user_identifier))

    @override
    async def find_one_by_user_handle(self, user_handle: bytes) -> UserEntityInterface | None:
        """Return the entity whose passkeys carry ``user_handle``, or ``None``."""
        async with self._lock:
            return self._by_handle.get(user_handle)

    @override
    async def save_user_entity(self, user_entity: UserEntityInterface) -> bool:
        """Store ``user_entity``, unless its user or its handle is held already."""
        refuse_placeholder_user_handle(user_entity.get_user_handle())
        user = (user_entity.get_realm(), user_entity.get_user_identifier())
        async with self._lock:
            if user_entity.get_user_handle() in self._by_handle or user in self._by_user:
                return False
            self._by_handle[user_entity.get_user_handle()] = user_entity
            self._by_user[user] = user_entity
            return True

    @override
    async def remove_user_entity(self, user_entity: UserEntityInterface) -> None:
        """Forget ``user_entity``, if it is held."""
        async with self._lock:
            held = self._by_handle.pop(user_entity.get_user_handle(), None)
            if held is not None:
                del self._by_user[(held.get_realm(), held.get_user_identifier())]
