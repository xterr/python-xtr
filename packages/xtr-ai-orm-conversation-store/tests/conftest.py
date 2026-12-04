"""A SQLite database of the test's own, with the conversation tables created."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from xtr_ai_orm_conversation_store import ConversationTables, OrmConversationStore

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


def pytest_configure(config: pytest.Config) -> None:
    # tmp_path directories stay in the package's own .tmp/, never in the system temp
    # directory, wherever pytest is started from. An explicit --basetemp still wins.
    chosen: object = config.getoption("basetemp")
    if chosen is None:
        scratch = Path(__file__).resolve().parents[1] / ".tmp"
        scratch.mkdir(exist_ok=True)
        config.option.basetemp = str(scratch / "pytest")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'ai.sqlite'}")
    metadata = MetaData()
    _ = ConversationTables.define(metadata)
    async with engine.begin() as connection:
        await connection.run_sync(metadata.create_all)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest.fixture
def store(engine: AsyncEngine) -> OrmConversationStore:
    return OrmConversationStore(engine)
