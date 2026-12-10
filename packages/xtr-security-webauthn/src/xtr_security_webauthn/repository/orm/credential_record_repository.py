"""Credential records in a database, each write one conditional statement."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast, final, override

from sqlalchemy import delete, or_, select, update
from sqlalchemy.exc import IntegrityError
from xtr_orm import own_unit_session

from xtr_security_webauthn._digest import digest
from xtr_security_webauthn._label import normalized_label
from xtr_security_webauthn.exception.credential_already_registered_error import (
    CredentialAlreadyRegisteredError,
)
from xtr_security_webauthn.persistence.mapping.mapped_table import mapped_table
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from sqlalchemy import ColumnElement, CursorResult, Delete, Table, Update
    from xtr_dependency_injection import ScopeFactoryInterface

    from xtr_security_webauthn.model.abstract_credential_record import AbstractCredentialRecord
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface

__all__ = ["CredentialRecordRepository"]

_CHANGED: Final = 1
"""How many rows a conditional write changes when it is the one that changed the record."""


@final
class CredentialRecordRepository(CredentialRecordRepositoryInterface):
    """Reads and writes the registered passkeys, each write one conditional statement.

    A record is found by the digest of its credential id — a key every
    database indexes, where an id of up to 1023 bytes is not — with the id
    itself compared beside it. :meth:`record_usage`, :meth:`update_label` and
    :meth:`remove_credential_record` are each one statement changing the row
    only where what they were decided on still holds, and answer with whether
    they changed it; :meth:`save_credential_record` is one insert the key
    refuses for an id held already.

    One of these serves the whole application, and holds no session: every
    read and every write runs in a unit of work of its own, opened through the
    scope factory, its session the unit's own on the connection. Every read
    goes to the primary, so the count guarding a removal and the lookup of a
    passkey already removed see the latest committed state even with
    replicas, where a replica could answer with a state already stale.
    """

    __slots__ = ("_connection", "_record_class", "_scope_factory")

    def __init__(
        self,
        scope_factory: ScopeFactoryInterface,
        connection: str,
        record_class: type[AbstractCredentialRecord],
    ) -> None:
        """Read and write the credential records of the connection named ``connection``.

        Args:
            scope_factory: What opens the unit of work each read and write
                runs in.
            connection: Which connection's session the unit reads and writes.
            record_class: The class a record row is read into.
        """
        self._scope_factory = scope_factory
        self._connection = connection
        self._record_class = record_class

    @override
    async def find_one_by_credential_id(
        self, credential_id: bytes
    ) -> CredentialRecordInterface | None:
        """Return the record of ``credential_id``, or ``None``."""
        records = mapped_table(self._record_class)
        async with own_unit_session(self._scope_factory, self._connection, primary=True) as session:
            read = await session.execute(
                select(self._record_class).where(
                    records.c["credential_id_digest"] == digest(credential_id),
                    records.c["credential_id"] == credential_id,
                )
            )
            return read.scalars().one_or_none()

    @override
    async def find_all_for_user_entity(
        self, user_entity: UserEntityInterface
    ) -> Sequence[CredentialRecordInterface]:
        """Return every record of the user ``user_entity`` names, oldest first."""
        records = mapped_table(self._record_class)
        async with own_unit_session(self._scope_factory, self._connection, primary=True) as session:
            read = await session.execute(
                select(self._record_class)
                .where(records.c["user_handle"] == user_entity.get_user_handle())
                .order_by(records.c["created_at"], records.c["credential_id_digest"])
            )
            return tuple(read.scalars().all())

    @override
    async def save_credential_record(self, record: CredentialRecordInterface) -> None:
        """Store ``record`` with one insert, and commit.

        The record is let go of before the commit, so it keeps what it holds
        whether or not the application's sessions expire what they commit.

        Raises:
            CredentialAlreadyRegisteredError: When the key refuses the insert.
                The store's own words are dropped rather than chained: they
                quote the values bound, the user's handle among them.
        """
        async with own_unit_session(self._scope_factory, self._connection) as session:
            session.add(record)
            try:
                await session.flush()
            except IntegrityError:
                await session.rollback()

                raise CredentialAlreadyRegisteredError(
                    "A passkey with this credential id is registered already."
                ) from None
            session.expunge(record)
            await session.commit()

    @override
    async def record_usage(
        self,
        record: CredentialRecordInterface,
        *,
        expected_usage_count: int,
        challenge_digest: str,
        sign_count: int,
        backup_state: bool,
        uv_initialized: bool,
        used_at: datetime,
    ) -> bool:
        """Record one accepted sign-in of ``record``, in one statement.

        Returns:
            Whether this call recorded it.
        """
        records = mapped_table(self._record_class)
        last_challenge = records.c["last_challenge_digest"]
        won = await self._changed(
            update(records)
            .where(
                *_identified(records, record),
                records.c["usage_count"] == expected_usage_count,
                or_(last_challenge.is_(None), last_challenge != challenge_digest),
            )
            .values(
                {
                    records.c["usage_count"]: expected_usage_count + 1,
                    last_challenge: challenge_digest,
                    records.c["sign_count"]: sign_count,
                    records.c["backup_state"]: backup_state,
                    records.c["uv_initialized"]: uv_initialized,
                    records.c["last_used_at"]: used_at,
                }
            ),
        )
        if won:
            _ = record.use(
                challenge_digest=challenge_digest,
                sign_count=sign_count,
                backup_state=backup_state,
                uv_initialized=uv_initialized,
                used_at=used_at,
            )

        return won

    @override
    async def update_label(self, record: CredentialRecordInterface, label: str) -> bool:
        """Give ``record`` the label ``label`` with one statement changing nothing else."""
        normalized = normalized_label(label)
        records = mapped_table(self._record_class)
        won = await self._changed(
            update(records)
            .where(
                *_identified(records, record),
                records.c["user_handle"] == record.get_user_handle(),
            )
            .values({records.c["label"]: normalized}),
        )
        if won:
            _ = record.rename(normalized)

        return won

    @override
    async def remove_credential_record(self, record: CredentialRecordInterface) -> bool:
        """Forget ``record`` with one statement, and say whether it was held."""
        records = mapped_table(self._record_class)
        return await self._changed(
            delete(records).where(
                *_identified(records, record),
                records.c["user_handle"] == record.get_user_handle(),
            ),
        )

    async def _changed(self, statement: Update | Delete) -> bool:
        """Run ``statement`` in a unit of its own, commit, and tell whether it changed one row."""
        async with own_unit_session(self._scope_factory, self._connection) as session:
            result = await session.execute(statement)
            await session.commit()

        return cast("CursorResult[object]", result).rowcount == _CHANGED


def _identified(
    records: Table, record: CredentialRecordInterface
) -> tuple[ColumnElement[bool], ...]:
    """Return the conditions finding ``record``'s row: its digest key, and its id beside it."""
    credential_id = record.get_credential_id()
    return (
        records.c["credential_id_digest"] == digest(credential_id),
        records.c["credential_id"] == credential_id,
    )
