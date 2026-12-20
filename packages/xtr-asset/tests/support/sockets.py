"""Ports of the loopback interface a dev server answers on, or does not."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

__all__ = ["closed_port", "listening"]


async def _hang_up(_: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    writer.close()
    await writer.wait_closed()


@asynccontextmanager
async def listening() -> AsyncGenerator[int]:
    """Accept connections on a free port of the loopback interface, and yield it."""
    server = await asyncio.start_server(_hang_up, "127.0.0.1", 0)
    async with server:
        # An IPv4 socket's name is its (host, port) pair.
        _, port = cast("tuple[str, int]", server.sockets[0].getsockname())
        yield port


async def closed_port() -> int:
    """Return a port of the loopback interface nothing listens on any more."""
    async with listening() as port:
        pass
    return port
