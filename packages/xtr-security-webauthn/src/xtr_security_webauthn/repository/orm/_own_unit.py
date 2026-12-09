"""A session of a unit of work of its own, for every read and write of a stored repository.

A private copy of xtr-security-two-factor's, until the family gives it a shared
home.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from sqlalchemy.ext.asyncio import AsyncSession
    from xtr_dependency_injection import ScopeFactoryInterface
    from xtr_orm import ConnectionRegistry

__all__ = ["OwnUnits"]


@final
@dataclass(frozen=True, slots=True)
class OwnUnits:
    """Opens a unit of work of its own, and reaches its session on one connection.

    A stored repository serves the whole application and holds no session:
    each of its reads and writes runs in a unit of work of its own — never the
    one the request being served has under way, so a write commits nothing the
    application has pending — opened through the kernel's scope factory, its
    session reached through the ORM's connection registry, which is what
    carries the application's session options and replica routing.

    Attributes:
        scope_factory: What opens the unit of work.
        connection_registry: What reaches the session of that unit.
        connection: Which connection's session the unit reads and writes.
    """

    scope_factory: ScopeFactoryInterface
    connection_registry: ConnectionRegistry
    connection: str

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession]:
        """Open a unit of work of its own, and hand over its session on the connection."""
        async with self.scope_factory.unit_of_work(join=False):
            yield await self.connection_registry.session(self.connection)
