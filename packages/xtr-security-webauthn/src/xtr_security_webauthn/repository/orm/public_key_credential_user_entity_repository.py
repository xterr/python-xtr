"""User entities in a database, one per user and realm."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from xtr_orm import own_unit_session

from xtr_security_webauthn._placeholders import refuse_placeholder_user_handle
from xtr_security_webauthn.persistence.mapping.mapped_table import mapped_table
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import ScopeFactoryInterface

    from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface

__all__ = ["PublicKeyCredentialUserEntityRepository"]


@final
class PublicKeyCredentialUserEntityRepository(PublicKeyCredentialUserEntityRepositoryInterface):
    """Reads and writes the users passkeys sign in, one entity per user and realm.

    Saving is one insert, which the table's keys — the handle, and the user
    within the realm — refuse for an entity held already: of two first
    registrations of one user racing, one entity is stored, and the other
    learns it from the answer.

    One of these serves the whole application, and holds no session: every
    read and every write runs in a unit of work of its own, opened through the
    scope factory, its session the unit's own on the connection. Every read
    goes to the primary, so a decision made on what it found — whether to
    sign a session out — sees the latest committed state even with replicas,
    where a replica could answer with a state already stale.
    """

    __slots__ = ("_connection", "_entity_class", "_scope_factory")

    def __init__(
        self,
        scope_factory: ScopeFactoryInterface,
        connection: str,
        entity_class: type[AbstractUserEntity],
    ) -> None:
        """Read and write the user entities of the connection named ``connection``.

        Args:
            scope_factory: What opens the unit of work each read and write
                runs in.
            connection: Which connection's session the unit reads and writes.
            entity_class: The class an entity row is read into.
        """
        self._scope_factory = scope_factory
        self._connection = connection
        self._entity_class = entity_class

    @override
    async def find_one_by_user_identifier(
        self, realm: str, user_identifier: str
    ) -> UserEntityInterface | None:
        """Return the entity of ``user_identifier`` in ``realm``, or ``None``."""
        entities = mapped_table(self._entity_class)
        async with own_unit_session(self._scope_factory, self._connection, primary=True) as session:
            read = await session.execute(
                select(self._entity_class).where(
                    entities.c["realm"] == realm,
                    entities.c["user_identifier"] == user_identifier,
                )
            )
            return read.scalars().one_or_none()

    @override
    async def find_one_by_user_handle(self, user_handle: bytes) -> UserEntityInterface | None:
        """Return the entity whose passkeys carry ``user_handle``, or ``None``."""
        entities = mapped_table(self._entity_class)
        async with own_unit_session(self._scope_factory, self._connection, primary=True) as session:
            read = await session.execute(
                select(self._entity_class).where(entities.c["user_handle"] == user_handle)
            )
            return read.scalars().one_or_none()

    @override
    async def save_user_entity(self, user_entity: UserEntityInterface) -> bool:
        """Store ``user_entity`` with one insert, and commit; ``False`` when a key refuses it.

        The entity is let go of before the commit, so it keeps what it holds
        whether or not the application's sessions expire what they commit.
        """
        refuse_placeholder_user_handle(user_entity.get_user_handle())
        async with own_unit_session(self._scope_factory, self._connection) as session:
            session.add(user_entity)
            try:
                await session.flush()
            except IntegrityError:
                await session.rollback()
                return False
            session.expunge(user_entity)
            await session.commit()

        return True

    @override
    async def remove_user_entity(self, user_entity: UserEntityInterface) -> None:
        """Forget ``user_entity``, and commit."""
        entities = mapped_table(self._entity_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
            _ = await session.execute(
                delete(entities).where(entities.c["user_handle"] == user_entity.get_user_handle())
            )
            await session.commit()
