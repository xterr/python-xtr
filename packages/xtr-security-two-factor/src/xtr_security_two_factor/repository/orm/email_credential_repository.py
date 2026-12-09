"""Email addresses in a database, a begun one confirmed by exactly one caller."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast, final, override

from sqlalchemy import delete, select, update
from xtr_orm import own_unit_session

from xtr_security_two_factor.persistence.mapping.mapped_table import mapped_table
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)

if TYPE_CHECKING:
    from datetime import datetime

    from sqlalchemy import CursorResult
    from xtr_dependency_injection import ScopeFactoryInterface

    from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface

__all__ = ["EmailCredentialRepository"]

_CLAIMED: Final = 1
"""How many rows a confirmation or a use claims when the address is still the one read."""

_CONFIRMED: Final = True
"""The standing of the address a sign-in sends its code to."""

_BEGUN: Final = False
"""The standing of the address enrolled and not proven yet."""


@final
class EmailCredentialRepository(EmailCredentialRepositoryInterface):
    """Reads and writes the users' addresses, and confirms a begun one atomically.

    :meth:`confirm` claims the begun row first, with one statement that
    changes it only while it is still begun, and goes on — forgetting the
    confirmed address and promoting the begun one — only when that statement
    changed it. All three run in one transaction, so a second confirmation
    waits on the row the first one claimed and then finds it confirmed, and a
    new address begun since has taken the begun row's place and is never
    promoted by a confirmation of the one it replaced.

    An address is read by its realm and user, and written by its identifier,
    not by the primary key of its table: an application's own class may have a
    key of its own, with the identifier a unique column beside it.

    One of these serves the whole application, and holds no session: every
    read and every write runs in a unit of work of its own, opened through the
    scope factory, its session the unit's own on the connection.
    """

    __slots__ = ("_connection", "_credential_class", "_scope_factory")

    def __init__(
        self,
        scope_factory: ScopeFactoryInterface,
        connection: str,
        credential_class: type[AbstractEmailCredential],
    ) -> None:
        """Read and write the addresses of the connection named ``connection``.

        Args:
            scope_factory: What opens the unit of work each read and write
                runs in.
            connection: Which connection's session the unit reads and writes.
            credential_class: The class an address row is read into.
        """
        self._scope_factory = scope_factory
        self._connection = connection
        self._credential_class = credential_class

    @override
    async def find(self, realm: str, user_identifier: str) -> EmailCredentialInterface | None:
        """Return the confirmed address of ``user_identifier`` in ``realm``, or ``None``."""
        return await self._find(realm, user_identifier, confirmed=_CONFIRMED)

    @override
    async def find_pending(
        self,
        realm: str,
        user_identifier: str,
    ) -> EmailCredentialInterface | None:
        """Return the address ``user_identifier`` began in ``realm`` and never confirmed."""
        return await self._find(realm, user_identifier, confirmed=_BEGUN)

    async def _find(
        self,
        realm: str,
        user_identifier: str,
        *,
        confirmed: bool,
    ) -> EmailCredentialInterface | None:
        """Return ``user_identifier``'s address of that standing in ``realm``, or ``None``."""
        credentials = mapped_table(self._credential_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
            read = await session.execute(
                select(self._credential_class).where(
                    credentials.c["realm"] == realm,
                    credentials.c["user_identifier"] == user_identifier,
                    credentials.c["confirmed"] == confirmed,
                ),
            )
            return read.scalars().one_or_none()

    @override
    async def save(self, credential: EmailCredentialInterface) -> None:
        """Store ``credential``, replacing the user's address of its standing; commit."""
        credentials = mapped_table(self._credential_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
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
    async def confirm(self, pending: EmailCredentialInterface, confirmed_at: datetime) -> bool:
        """Promote ``pending`` while it is still its user's begun address, in one transaction.

        Returns:
            Whether this call is what confirmed it: ``True`` when the claim
            found the row still begun, ``False`` when it was confirmed
            already, replaced, removed or never stored.
        """
        credentials = mapped_table(self._credential_class)
        realm, user_identifier = pending.get_realm(), pending.get_user_identifier()
        async with own_unit_session(self._scope_factory, self._connection) as session:
            claimed = await session.execute(
                update(credentials)
                .where(
                    credentials.c["identifier"] == pending.get_identifier(),
                    credentials.c["realm"] == realm,
                    credentials.c["user_identifier"] == user_identifier,
                    credentials.c["confirmed"] == _BEGUN,
                )
                .values({credentials.c["confirmed_at"]: confirmed_at}),
            )
            won = cast("CursorResult[object]", claimed).rowcount == _CLAIMED
            if won:
                # The confirmed address goes first: the unique key holds one
                # confirmed row per user, so the promotion would collide with it.
                _ = await session.execute(
                    delete(credentials).where(
                        credentials.c["realm"] == realm,
                        credentials.c["user_identifier"] == user_identifier,
                        credentials.c["confirmed"] == _CONFIRMED,
                    ),
                )
                _ = await session.execute(
                    update(credentials)
                    .where(credentials.c["identifier"] == pending.get_identifier())
                    .values({credentials.c["confirmed"]: _CONFIRMED}),
                )
            await session.commit()
        if won:
            _ = pending.confirm(confirmed_at)

        return won

    @override
    async def mark_used(self, credential: EmailCredentialInterface, used_at: datetime) -> None:
        """Write the use on the row of ``credential`` alone, while it is still confirmed; commit.

        One statement setting the one column, conditioned on the row still
        being the user's confirmed address: an address a confirmation replaced
        while the code was checked is gone, and is never merged back.
        """
        credentials = mapped_table(self._credential_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
            marked = await session.execute(
                update(credentials)
                .where(
                    credentials.c["identifier"] == credential.get_identifier(),
                    credentials.c["realm"] == credential.get_realm(),
                    credentials.c["user_identifier"] == credential.get_user_identifier(),
                    credentials.c["confirmed"] == _CONFIRMED,
                )
                .values({credentials.c["last_used_at"]: used_at}),
            )
            await session.commit()
        if cast("CursorResult[object]", marked).rowcount == _CLAIMED:
            _ = credential.use(used_at)

    @override
    async def remove(self, credential: EmailCredentialInterface) -> None:
        """Forget ``credential``, and commit; one that replaced it since stays."""
        credentials = mapped_table(self._credential_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
            _ = await session.execute(
                delete(credentials).where(
                    credentials.c["identifier"] == credential.get_identifier(),
                ),
            )
            await session.commit()

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every address of ``user_identifier`` in ``realm``, and commit."""
        credentials = mapped_table(self._credential_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
            _ = await session.execute(
                delete(credentials).where(
                    credentials.c["realm"] == realm,
                    credentials.c["user_identifier"] == user_identifier,
                ),
            )
            await session.commit()
