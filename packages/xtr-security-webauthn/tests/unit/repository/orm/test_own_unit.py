"""A session of a unit of work of its own, for every read and write of a stored repository."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.orm import CONNECTION, stored
from tests.support.records import a_user_entity
from xtr_security_webauthn.repository.orm._own_unit import OwnUnits

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


async def test_the_session_handed_over_belongs_to_a_unit_of_its_own(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        units = OwnUnits(scope_factory, connection_registry, CONNECTION)

        async with scope_factory.unit_of_work():
            under_way = await connection_registry.session(CONNECTION)
            async with units.session() as session:
                own = session

        assert own is not under_way


async def test_what_the_session_commits_is_stored(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        units = OwnUnits(scope_factory, connection_registry, CONNECTION)

        async with units.session() as session:
            session.add(a_user_entity())
            await session.commit()

        assert await database.count("webauthn_user_entity") == 1
