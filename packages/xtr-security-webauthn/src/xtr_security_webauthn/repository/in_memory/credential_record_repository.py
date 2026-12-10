"""Credential records kept in this process, each write decided under one lock."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, final, override

from xtr_security_webauthn._label import normalized_label
from xtr_security_webauthn.exception.credential_already_registered_error import (
    CredentialAlreadyRegisteredError,
)
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface

__all__ = ["CredentialRecordRepository"]


@final
class CredentialRecordRepository(CredentialRecordRepositoryInterface):
    """Holds the records by credential id, for one process.

    For tests and single-process demonstrations. Every method runs under the
    store's one lock, so a write decides on what it reads before anyone else
    reads again — the guarantee a conditional statement gives against a
    database. Across processes it gives nothing, because there is nothing
    shared to race over. A record found is the one stored, which a winning
    write changes in place.
    """

    __slots__ = ("_lock", "_records")

    def __init__(self) -> None:
        """Hold no record yet."""
        self._records: dict[bytes, CredentialRecordInterface] = {}
        self._lock = asyncio.Lock()

    @override
    def __repr__(self) -> str:
        """Name the type and how many records are held, never whose."""
        return f"{type(self).__name__}(held={len(self._records)})"

    @override
    async def find_one_by_credential_id(
        self, credential_id: bytes
    ) -> CredentialRecordInterface | None:
        """Return the record of ``credential_id``, or ``None``."""
        async with self._lock:
            return self._records.get(credential_id)

    @override
    async def find_all_for_user_entity(
        self, user_entity: UserEntityInterface
    ) -> Sequence[CredentialRecordInterface]:
        """Return every record of the user ``user_entity`` names, oldest first."""
        user_handle = user_entity.get_user_handle()
        async with self._lock:
            held = [
                record
                for record in self._records.values()
                if record.get_user_handle() == user_handle
            ]
        return tuple(sorted(held, key=lambda record: record.get_created_at()))

    @override
    async def save_credential_record(self, record: CredentialRecordInterface) -> None:
        """Store ``record``, refusing a credential id held already."""
        async with self._lock:
            if record.get_credential_id() in self._records:
                raise CredentialAlreadyRegisteredError(
                    "A passkey with this credential id is registered already."
                )
            self._records[record.get_credential_id()] = record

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
        """Record one accepted sign-in of ``record``, and say whether this call did."""
        async with self._lock:
            stored = self._records.get(record.get_credential_id())
            if (
                stored is None
                or stored.get_usage_count() != expected_usage_count
                or stored.get_last_challenge_digest() == challenge_digest
            ):
                return False
            for changed in (stored,) if record is stored else (stored, record):
                _ = changed.use(
                    challenge_digest=challenge_digest,
                    sign_count=sign_count,
                    backup_state=backup_state,
                    uv_initialized=uv_initialized,
                    used_at=used_at,
                )
            return True

    @override
    async def update_label(self, record: CredentialRecordInterface, label: str) -> bool:
        """Give ``record`` the label ``label``, changing nothing else."""
        normalized = normalized_label(label)
        async with self._lock:
            stored = self._held(record)
            if stored is None:
                return False
            _ = stored.rename(normalized)
            if record is not stored:
                _ = record.rename(normalized)
            return True

    @override
    async def remove_credential_record(self, record: CredentialRecordInterface) -> bool:
        """Forget ``record``, and say whether it was held."""
        async with self._lock:
            if self._held(record) is None:
                return False
            del self._records[record.get_credential_id()]
            return True

    def _held(self, record: CredentialRecordInterface) -> CredentialRecordInterface | None:
        """Return the record held under ``record``'s credential id and user handle, if any."""
        stored = self._records.get(record.get_credential_id())
        if stored is None or stored.get_user_handle() != record.get_user_handle():
            return None
        return stored
