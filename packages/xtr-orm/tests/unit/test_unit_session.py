"""Unit tests for :func:`xtr_orm.own_unit_session`; the database is a SQLite file."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from typing import TYPE_CHECKING, cast

import pytest
from sqlalchemy import text
from xtr_dependency_injection import Kernel, ScopeFactoryInterface

from xtr_orm import ConnectionRegistry, own_unit_session

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


def _kernel(tmp_path: Path) -> Kernel:
    """Return a kernel whose default connection's database holds one probe table."""
    with closing(sqlite3.connect(tmp_path / "app.sqlite")) as database:
        _ = database.execute("create table probe (value integer)")
        database.commit()
    return Kernel(
        "tests.fixtures.app_orm",
        env="test",
        environ={
            "ORM_TEST_URL": f"sqlite+aiosqlite:///{tmp_path / 'app.sqlite'}",
            "ORM_TEST_REPORTS_URL": f"sqlite+aiosqlite:///{tmp_path / 'reports.sqlite'}",
            "ORM_TEST_MIGRATIONS": str(tmp_path / "migrations"),
        },
    )


def _probed(tmp_path: Path) -> int:
    """Return how many rows the probe table holds, read outside every session."""
    with closing(sqlite3.connect(tmp_path / "app.sqlite")) as database:
        return cast("int", database.execute("select count(*) from probe").fetchone()[0])


async def test_what_the_unit_commits_stays_stored_through_a_rollback_of_the_one_under_way(
    tmp_path: Path,
) -> None:
    async with await _kernel(tmp_path).boot() as booted:
        scope_factory = await booted.container.get(ScopeFactoryInterface)
        registry = await booted.container.get(ConnectionRegistry)

        async with scope_factory.unit_of_work():
            async with own_unit_session(scope_factory) as session:
                _ = await session.execute(text("insert into probe values (1)"))
                await session.commit()

            # Pending in the unit under way, which ends without committing it.
            under_way = await registry.session()
            _ = await under_way.execute(text("insert into probe values (7)"))

        assert _probed(tmp_path) == 1


async def test_the_session_handed_over_is_not_the_one_of_the_unit_under_way(
    tmp_path: Path,
) -> None:
    async with await _kernel(tmp_path).boot() as booted:
        scope_factory = await booted.container.get(ScopeFactoryInterface)
        registry = await booted.container.get(ConnectionRegistry)

        async with scope_factory.unit_of_work():
            under_way = await registry.session()
            async with own_unit_session(scope_factory) as session:
                own = session

        assert own is not under_way


async def test_the_session_is_the_one_the_registry_hands_over_within_the_unit(
    tmp_path: Path,
) -> None:
    async with await _kernel(tmp_path).boot() as booted:
        scope_factory = await booted.container.get(ScopeFactoryInterface)
        registry = await booted.container.get(ConnectionRegistry)

        async with own_unit_session(scope_factory) as session:
            assert await registry.session() is session
