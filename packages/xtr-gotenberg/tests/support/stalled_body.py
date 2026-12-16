"""A response body that stops arriving half way, for as long as the test wants."""

from __future__ import annotations

import asyncio
import os
from typing import TYPE_CHECKING, final, override

from xtr_http_message_contracts import StreamInterface

if TYPE_CHECKING:
    from typing import BinaryIO

__all__ = ["StalledBody"]


@final
class StalledBody(StreamInterface):
    """Hands over the pieces it was given, then waits for one that never comes.

    What a slow conversion looks like from the reading side: the first bytes are in and the
    rest is awaited. ``stalled`` is set once a read is waiting, so a test acts at that very
    moment; ``closed`` says whether the body was let go of.
    """

    def __init__(self, *pieces: bytes) -> None:
        self._pieces = list(pieces)
        self._position = 0
        self.stalled = asyncio.Event()
        self.closed = False

    @override
    async def close(self) -> None:
        self.closed = True

    @override
    def detach(self) -> BinaryIO | None:
        return None

    @override
    def get_size(self) -> int | None:
        return None

    @override
    def tell(self) -> int:
        return self._position

    @override
    def eof(self) -> bool:
        return False

    @override
    def is_seekable(self) -> bool:
        return False

    @override
    async def seek(self, offset: int, whence: int = os.SEEK_SET) -> None:
        raise RuntimeError("A body still arriving cannot be moved in.")

    @override
    async def rewind(self) -> None:
        await self.seek(0)

    @override
    def is_writable(self) -> bool:
        return False

    @override
    async def write(self, data: bytes) -> int:
        raise RuntimeError("A response body cannot be written to.")

    @override
    def is_readable(self) -> bool:
        return not self.closed

    @override
    async def read(self, length: int) -> bytes:
        if self.closed:
            raise RuntimeError("The response body is closed.")
        if self._pieces:
            piece = self._pieces.pop(0)
            self._position += len(piece)
            return piece

        self.stalled.set()
        _ = await asyncio.Event().wait()
        return b""

    @override
    async def get_contents(self) -> bytes:
        return await self.read(0)

    @override
    def get_metadata(self, key: str | None = None) -> object:
        return None
