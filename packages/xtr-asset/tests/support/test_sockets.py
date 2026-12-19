"""A listening port accepts a connection; a closed one refuses it."""

from __future__ import annotations

import asyncio

import pytest

from tests.support.sockets import closed_port, listening

pytestmark = pytest.mark.anyio


async def test_a_listening_port_accepts_a_connection() -> None:
    async with listening() as port:
        _, writer = await asyncio.open_connection("127.0.0.1", port)
        writer.close()
        await writer.wait_closed()


async def test_a_closed_port_refuses_a_connection() -> None:
    with pytest.raises(ConnectionRefusedError):
        _ = await asyncio.open_connection("127.0.0.1", await closed_port())
