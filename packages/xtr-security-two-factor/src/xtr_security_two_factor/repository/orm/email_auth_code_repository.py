"""Emailed codes in a database, each spent and counted by exactly one caller."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast, final, override

from sqlalchemy import delete, select, update
from xtr_orm import own_unit_session

from xtr_security_two_factor.persistence.mapping.mapped_table import mapped_table
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)

if TYPE_CHECKING:
    from datetime import datetime

    from sqlalchemy import CursorResult
    from xtr_dependency_injection import ScopeFactoryInterface

    from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
    from xtr_security_two_factor.model.email_auth_code_interface import EmailAuthCodeInterface

__all__ = ["EmailAuthCodeRepository"]

_CHANGED: Final = 1
"""How many rows a conditional write changes when it is the one that changed the code."""


@final
class EmailAuthCodeRepository(EmailAuthCodeRepositoryInterface):
    """Issues the emailed codes, spends one atomically, and counts its wrong tries atomically.

    :meth:`spend` is one statement that marks a code spent only where it is
    not, and answers with whether it changed anything. :meth:`record_failure`
    counts a try with one statement that changes the code only while it is
    unspent, then — in the same transaction, the row still held — reads the
    count back and spends the code on the last try allowed: a second try waits
    on the row and then finds the count the first one left, or the code spent.

    A code is read by its realm, user and purpose, and written by its
    identifier, not by the primary key of its table: an application's own class
    may have a key of its own, with the identifier a unique column beside it.

    One of these serves the whole application, and holds no session: every
    read and every write runs in a unit of work of its own, opened through the
    scope factory, its session the unit's own on the connection.
    """

    __slots__ = ("_code_class", "_connection", "_scope_factory")

    def __init__(
        self,
        scope_factory: ScopeFactoryInterface,
        connection: str,
        code_class: type[AbstractEmailAuthCode],
    ) -> None:
        """Read and write the emailed codes of the connection named ``connection``.

        Args:
            scope_factory: What opens the unit of work each read and write
                runs in.
            connection: Which connection's session the unit reads and writes.
            code_class: The class an emailed code row is read into.
        """
        self._scope_factory = scope_factory
        self._connection = connection
        self._code_class = code_class

    @override
    async def find_active(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
        now: datetime,
    ) -> EmailAuthCodeInterface | None:
        """Return the live code of ``user_identifier`` in ``realm`` for ``purpose``, or ``None``."""
        codes = mapped_table(self._code_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
            read = await session.execute(
                select(self._code_class)
                .where(
                    codes.c["realm"] == realm,
                    codes.c["user_identifier"] == user_identifier,
                    codes.c["purpose"] == purpose,
                    codes.c["used_at"].is_(None),
                    codes.c["expires_at"] >= now,
                )
                .order_by(codes.c["sent_at"].desc())
                .limit(1),
            )
            return read.scalars().first()

    @override
    async def find_last(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
    ) -> EmailAuthCodeInterface | None:
        """Return the code last sent to ``user_identifier`` in ``realm`` for ``purpose``."""
        codes = mapped_table(self._code_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
            read = await session.execute(
                select(self._code_class)
                .where(
                    codes.c["realm"] == realm,
                    codes.c["user_identifier"] == user_identifier,
                    codes.c["purpose"] == purpose,
                )
                .order_by(codes.c["sent_at"].desc())
                .limit(1),
            )
            return read.scalars().first()

    @override
    async def issue(self, code: EmailAuthCodeInterface) -> None:
        """Store ``code``, spend the others of its user, realm and purpose, and commit."""
        codes = mapped_table(self._code_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
            _ = await session.execute(
                update(codes)
                .where(
                    codes.c["realm"] == code.get_realm(),
                    codes.c["user_identifier"] == code.get_user_identifier(),
                    codes.c["purpose"] == code.get_purpose(),
                    codes.c["used_at"].is_(None),
                    codes.c["identifier"] != code.get_identifier(),
                )
                .values({codes.c["used_at"]: code.get_sent_at()}),
            )
            _ = await session.merge(code)
            await session.commit()

    @override
    async def spend(self, code: EmailAuthCodeInterface, used_at: datetime) -> bool:
        """Record that ``code`` was spent, in one step.

        Returns:
            Whether this call is what spent it: ``True`` when the statement
            found the code unspent, ``False`` when it was spent already or is
            not stored.
        """
        codes = mapped_table(self._code_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
            spent = await session.execute(
                update(codes)
                .where(
                    codes.c["identifier"] == code.get_identifier(),
                    codes.c["used_at"].is_(None),
                )
                .values({codes.c["used_at"]: used_at}),
            )
            await session.commit()
        won = cast("CursorResult[object]", spent).rowcount == _CHANGED
        if won:
            _ = code.use(used_at)

        return won

    @override
    async def record_failure(
        self,
        code: EmailAuthCodeInterface,
        max_attempts: int,
        failed_at: datetime,
    ) -> int:
        """Count one wrong try against ``code`` in one transaction; spend it on the last allowed.

        Returns:
            The wrong tries now recorded against the code, or ``0`` when the
            statement found it spent already or not stored.
        """
        codes = mapped_table(self._code_class)
        identified = codes.c["identifier"] == code.get_identifier()
        attempts = 0
        async with own_unit_session(self._scope_factory, self._connection) as session:
            counted = await session.execute(
                update(codes)
                .where(identified, codes.c["used_at"].is_(None))
                .values({codes.c["attempts"]: codes.c["attempts"] + 1}),
            )
            if cast("CursorResult[object]", counted).rowcount == _CHANGED:
                read = await session.execute(select(codes.c["attempts"]).where(identified))
                attempts = cast("int", read.scalar_one())
                if attempts >= max_attempts:
                    _ = await session.execute(
                        update(codes).where(identified).values({codes.c["used_at"]: failed_at}),
                    )
            await session.commit()
        if attempts:
            _ = code.record_failure(max_attempts, failed_at)

        return attempts

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every code of ``user_identifier`` in ``realm``, for any purpose; commit."""
        codes = mapped_table(self._code_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
            _ = await session.execute(
                delete(codes).where(
                    codes.c["realm"] == realm,
                    codes.c["user_identifier"] == user_identifier,
                ),
            )
            await session.commit()

    @override
    async def clear_expired(self, now: datetime) -> int:
        """Forget every code that has ended by ``now``, commit, and return how many went."""
        codes = mapped_table(self._code_class)
        async with own_unit_session(self._scope_factory, self._connection) as session:
            swept = await session.execute(delete(codes).where(codes.c["expires_at"] < now))
            await session.commit()

        return cast("CursorResult[object]", swept).rowcount
