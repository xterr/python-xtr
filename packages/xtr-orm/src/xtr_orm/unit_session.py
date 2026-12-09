"""The session of a unit of work of the caller's own, for work that must not ride the request's."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from .connection_registry import DEFAULT_CONNECTION

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from xtr_dependency_injection import ScopeFactoryInterface

__all__ = ["own_unit_session"]


@asynccontextmanager
async def own_unit_session(
    scope_factory: ScopeFactoryInterface, connection: str = DEFAULT_CONNECTION
) -> AsyncGenerator[AsyncSession]:
    """Open a unit of work of the caller's own, and yield its session on ``connection``.

    Never the unit of the request being served: a write committed inside would
    commit whatever the application has pending, and a rollback of that request
    would take back what this block already stored. The unit is a full one —
    its session is built as the application configured it, the unit
    participants are told of it, and it is closed when the block ends — and
    the session it yields is the same one :meth:`ConnectionRegistry.session`
    returns for that connection, the application's session options and replica
    routing included.

    Args:
        scope_factory: What opens the unit of work.
        connection: Which connection's session the unit reads and writes.
    """
    async with scope_factory.unit_of_work(join=False) as unit:
        yield await unit.get(AsyncSession, connection)
