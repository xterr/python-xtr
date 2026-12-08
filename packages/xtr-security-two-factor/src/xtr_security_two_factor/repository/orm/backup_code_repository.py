"""Backup codes in a database, each spent by exactly one caller."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast, final, override

from sqlalchemy import delete, select, update

from xtr_security_two_factor.persistence.mapping.mapped_table import mapped_table
from xtr_security_two_factor.repository._backup_code_owner import refuse_codes_of_another_user
from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from sqlalchemy import CursorResult
    from xtr_dependency_injection import ScopeFactoryInterface
    from xtr_orm import ConnectionRegistry

    from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode
    from xtr_security_two_factor.model.backup_code_interface import BackupCodeInterface

__all__ = ["BackupCodeRepository"]

_SPENT: Final = 1
"""How many rows a spend changes when it is the one that spent the code."""


@final
class BackupCodeRepository(BackupCodeRepositoryInterface):
    """Reads and replaces each user's backup codes, and spends one atomically.

    :meth:`spend` is one statement that marks a code spent only where it is
    not, and answers with whether it changed anything: two sign-ins can both
    read a code as unspent, but only one update finds it so. Replacing a
    user's codes forgets the old ones and stores the new in one unit, so a
    reader never finds the user with both sets or with neither.

    One of these serves the whole application, and holds no session: every
    read and every write runs in a unit of work of its own, opened through the
    scope factory, its session reached through the connection registry.
    """

    __slots__ = ("_code_class", "_connection", "_connection_registry", "_scope_factory")

    def __init__(
        self,
        scope_factory: ScopeFactoryInterface,
        connection_registry: ConnectionRegistry,
        connection: str,
        code_class: type[AbstractBackupCode],
    ) -> None:
        """Read and write the backup codes of the connection named ``connection``.

        Args:
            scope_factory: What opens the unit of work each read and write
                runs in.
            connection_registry: What reaches the session of that unit.
            connection: Which connection's session the unit reads and writes.
            code_class: The class a backup code row is read into.
        """
        self._scope_factory = scope_factory
        self._connection_registry = connection_registry
        self._connection = connection
        self._code_class = code_class

    @override
    async def find_unused(self, realm: str, user_identifier: str) -> Sequence[BackupCodeInterface]:
        """Return the codes of ``user_identifier`` in ``realm`` not spent yet."""
        codes = mapped_table(self._code_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            read = await session.execute(
                select(self._code_class)
                .where(
                    codes.c["realm"] == realm,
                    codes.c["user_identifier"] == user_identifier,
                    codes.c["used_at"].is_(None),
                )
                .order_by(codes.c["identifier"]),
            )
            return tuple(read.scalars().all())

    @override
    async def replace_all(
        self,
        realm: str,
        user_identifier: str,
        codes: Sequence[BackupCodeInterface],
    ) -> None:
        """Replace every code of ``user_identifier`` in ``realm`` with ``codes``, and commit.

        Raises:
            InvalidArgumentError: When a code belongs to another user or realm.
        """
        refuse_codes_of_another_user(realm, user_identifier, codes)
        table = mapped_table(self._code_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            _ = await session.execute(
                delete(table).where(
                    table.c["realm"] == realm,
                    table.c["user_identifier"] == user_identifier,
                ),
            )
            for code in codes:
                _ = await session.merge(code)
            await session.commit()

    @override
    async def spend(self, code: BackupCodeInterface, used_at: datetime) -> bool:
        """Record that ``code`` was spent, in one step.

        Returns:
            Whether this call is what spent it: ``True`` when the statement
            found the code unspent, ``False`` when it was spent already or is
            not stored.
        """
        codes = mapped_table(self._code_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            spent = await session.execute(
                update(codes)
                .where(
                    codes.c["identifier"] == code.get_identifier(),
                    codes.c["used_at"].is_(None),
                )
                .values({codes.c["used_at"]: used_at}),
            )
            await session.commit()
        won = cast("CursorResult[object]", spent).rowcount == _SPENT
        if won:
            _ = code.use(used_at)

        return won

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every code of ``user_identifier`` in ``realm``, spent or not, and commit."""
        codes = mapped_table(self._code_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            _ = await session.execute(
                delete(codes).where(
                    codes.c["realm"] == realm,
                    codes.c["user_identifier"] == user_identifier,
                ),
            )
            await session.commit()
