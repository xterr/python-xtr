"""Authenticator-app enrolments in a database, a time step claimed by exactly one caller."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast, final, override

from sqlalchemy import delete, or_, select, update

from xtr_security_two_factor.persistence.mapping.mapped_table import mapped_table
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)

if TYPE_CHECKING:
    from datetime import datetime

    from sqlalchemy import CursorResult
    from xtr_dependency_injection import ScopeFactoryInterface
    from xtr_orm import ConnectionRegistry

    from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential
    from xtr_security_two_factor.model.totp_credential_interface import TotpCredentialInterface

__all__ = ["TotpCredentialRepository"]

_CLAIMED: Final = 1
"""How many rows a claim changes when it is the one that claimed the step."""


@final
class TotpCredentialRepository(TotpCredentialRepositoryInterface):
    """Reads and writes the users' enrolments, and claims a time step atomically.

    :meth:`claim_time_step` is one statement that records the step only where
    no step as late was recorded, and answers with whether it changed
    anything. That is what closes the window two sign-ins submitting the same
    code would otherwise race through: both can read the enrolment as never
    having seen the step, but only one update finds it so.

    An enrolment is read by its realm and user, and written by its
    identifier, not by the primary key of its table: an application's own
    class may have a key of its own, with the identifier a unique column
    beside it. A user's confirmed enrolment and the one begun are told apart
    by the ``confirmed`` column, which the table's unique key covers beside
    the realm and the user.

    One of these serves the whole application, and holds no session: every
    read and every write runs in a unit of work of its own, opened through the
    scope factory, its session reached through the connection registry — so
    claiming a step commits nothing the application has pending.
    """

    __slots__ = ("_connection", "_connection_registry", "_credential_class", "_scope_factory")

    def __init__(
        self,
        scope_factory: ScopeFactoryInterface,
        connection_registry: ConnectionRegistry,
        connection: str,
        credential_class: type[AbstractTotpCredential],
    ) -> None:
        """Read and write the enrolments of the connection named ``connection``.

        Args:
            scope_factory: What opens the unit of work each read and write
                runs in.
            connection_registry: What reaches the session of that unit.
            connection: Which connection's session the unit reads and writes.
            credential_class: The class an enrolment row is read into.
        """
        self._scope_factory = scope_factory
        self._connection_registry = connection_registry
        self._connection = connection
        self._credential_class = credential_class

    @override
    async def find(self, realm: str, user_identifier: str) -> TotpCredentialInterface | None:
        """Return the confirmed enrolment of ``user_identifier`` in ``realm``, or ``None``."""
        return await self._find(realm, user_identifier, confirmed=True)

    @override
    async def find_pending(
        self,
        realm: str,
        user_identifier: str,
    ) -> TotpCredentialInterface | None:
        """Return the enrolment ``user_identifier`` began in ``realm`` and never confirmed."""
        return await self._find(realm, user_identifier, confirmed=False)

    async def _find(
        self,
        realm: str,
        user_identifier: str,
        *,
        confirmed: bool,
    ) -> TotpCredentialInterface | None:
        """Return ``user_identifier``'s enrolment of that standing in ``realm``, or ``None``."""
        credentials = mapped_table(self._credential_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            read = await session.execute(
                select(self._credential_class).where(
                    credentials.c["realm"] == realm,
                    credentials.c["user_identifier"] == user_identifier,
                    credentials.c["confirmed"] == confirmed,
                ),
            )
            return read.scalars().one_or_none()

    @override
    async def save(self, credential: TotpCredentialInterface) -> None:
        """Store ``credential``, replacing the user's enrolment of its standing; commit."""
        credentials = mapped_table(self._credential_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            _ = await session.execute(
                delete(credentials).where(
                    credentials.c["realm"] == credential.get_realm(),
                    credentials.c["user_identifier"] == credential.get_user_identifier(),
                    credentials.c["confirmed"] == credential.is_confirmed(),
                    credentials.c["identifier"] != credential.get_identifier(),
                ),
            )
            _ = await session.merge(credential)
            await session.commit()

    @override
    async def remove(self, credential: TotpCredentialInterface) -> None:
        """Forget ``credential``, and commit; one that replaced it since stays."""
        credentials = mapped_table(self._credential_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            _ = await session.execute(
                delete(credentials).where(
                    credentials.c["identifier"] == credential.get_identifier(),
                ),
            )
            await session.commit()

    @override
    async def claim_time_step(
        self,
        credential: TotpCredentialInterface,
        time_step: int,
        used_at: datetime,
    ) -> bool:
        """Record that a code of ``time_step`` was accepted, in one step.

        Returns:
            Whether this call is what claimed it: ``True`` when the statement
            found the enrolment with no step as late recorded, ``False`` when
            one was, or the enrolment is not stored.
        """
        credentials = mapped_table(self._credential_class)
        last_used = credentials.c["last_used_time_step"]
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            claimed = await session.execute(
                update(credentials)
                .where(
                    credentials.c["identifier"] == credential.get_identifier(),
                    or_(last_used.is_(None), last_used < time_step),
                )
                .values({last_used: time_step, credentials.c["last_used_at"]: used_at}),
            )
            await session.commit()
        won = cast("CursorResult[object]", claimed).rowcount == _CLAIMED
        if won:
            _ = credential.use_time_step(time_step, used_at)

        return won
