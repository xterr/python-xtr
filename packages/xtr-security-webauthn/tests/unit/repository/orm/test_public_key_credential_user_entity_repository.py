"""User entities in a database, one per user and realm.

What every repository does is the contract suite's
(``tests/integration/test_repository_contract.py``); this is what only the
stored one does: it writes in a unit of work of its own, and commits.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.orm import CONNECTION, stored
from tests.support.records import OTHER_HANDLE, a_user_entity
from xtr_security_webauthn.model.user_entity import UserEntity
from xtr_security_webauthn.repository.orm.public_key_credential_user_entity_repository import (
    PublicKeyCredentialUserEntityRepository,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


async def test_a_save_commits_its_own_unit_and_nothing_of_the_one_under_way(
    tmp_path: Path,
) -> None:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        repository = PublicKeyCredentialUserEntityRepository(
            scope_factory, connection_registry, CONNECTION, UserEntity
        )

        async with scope_factory.unit_of_work():
            under_way = await connection_registry.session(CONNECTION)
            under_way.add(a_user_entity("bob", user_handle=OTHER_HANDLE))

            assert await repository.save_user_entity(a_user_entity())

        assert await database.count("webauthn_user_entity") == 1
        assert await repository.find_one_by_user_identifier("default", "bob") is None


async def test_a_saved_entity_stays_readable_though_the_sessions_expire_what_they_commit(
    tmp_path: Path,
) -> None:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units(expire_on_commit=True)
        repository = PublicKeyCredentialUserEntityRepository(
            scope_factory, connection_registry, CONNECTION, UserEntity
        )
        entity = a_user_entity()

        assert await repository.save_user_entity(entity)

        assert entity.get_user_identifier() == "ada"
