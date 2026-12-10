"""Credential records in a database, each written by one conditional statement.

What every repository does is the contract suite's
(``tests/integration/test_repository_contract.py``); this is what only the
stored one does: it writes in a unit of work of its own, and commits, and its
reads run stuck to the primary.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

import pytest
from xtr_orm import own_unit_session

from tests.support.orm import CONNECTION, stored
from tests.support.records import (
    CREDENTIAL_ID,
    OTHER_HANDLE,
    a_credential_record,
    a_user_entity,
)
from xtr_security_webauthn.model.credential_record import CredentialRecord
from xtr_security_webauthn.repository.orm.credential_record_repository import (
    CredentialRecordRepository,
)

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator
    from pathlib import Path

    from sqlalchemy.ext.asyncio import AsyncSession
    from xtr_dependency_injection import ScopeFactoryInterface

pytestmark = pytest.mark.anyio


async def test_a_save_commits_its_own_unit_and_nothing_of_the_one_under_way(
    tmp_path: Path,
) -> None:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        repository = CredentialRecordRepository(scope_factory, CONNECTION, CredentialRecord)

        async with scope_factory.unit_of_work():
            # Pending in the unit under way, which ends without committing it:
            # were the save made in that unit, its commit would store this too.
            under_way = await connection_registry.session(CONNECTION)
            under_way.add(a_credential_record(b"\x0b" * 16, user_handle=OTHER_HANDLE))

            await repository.save_credential_record(a_credential_record())

        assert await database.count("webauthn_credential_record") == 1
        assert await repository.find_one_by_credential_id(b"\x0b" * 16) is None


async def test_a_saved_record_stays_readable_though_the_sessions_expire_what_they_commit(
    tmp_path: Path,
) -> None:
    async with stored(tmp_path) as database:
        scope_factory, _ = await database.units(expire_on_commit=True)
        repository = CredentialRecordRepository(scope_factory, CONNECTION, CredentialRecord)
        record = a_credential_record(label="Phone")

        await repository.save_credential_record(record)

        assert record.get_label() == "Phone"


async def test_each_read_opens_its_unit_stuck_to_the_primary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async with stored(tmp_path) as database:
        scope_factory, _ = await database.units()
        repository = CredentialRecordRepository(scope_factory, CONNECTION, CredentialRecord)

        primaries: list[bool] = []

        @asynccontextmanager
        async def recording_own_unit_session(
            scope_factory: ScopeFactoryInterface, connection: str, *, primary: bool = False
        ) -> AsyncGenerator[AsyncSession]:
            primaries.append(primary)
            async with own_unit_session(scope_factory, connection, primary=primary) as session:
                yield session

        monkeypatch.setattr(
            "xtr_security_webauthn.repository.orm.credential_record_repository.own_unit_session",
            recording_own_unit_session,
        )

        _ = await repository.find_one_by_credential_id(CREDENTIAL_ID)
        _ = await repository.find_all_for_user_entity(a_user_entity())

        assert primaries == [True, True]
