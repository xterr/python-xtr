"""Files as a processor reads them: a few chunks, arriving in order."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

__all__ = ["SourceBrokeError", "Stalling", "arriving", "breaking_after"]


class SourceBrokeError(Exception):
    """What a source raises when the file stops arriving half way."""


async def arriving(*pieces: bytes) -> AsyncGenerator[bytes]:
    """A file that arrives whole, a piece at a time."""
    for piece in pieces:
        yield piece


async def breaking_after(*pieces: bytes) -> AsyncGenerator[bytes]:
    """A file whose transfer breaks once ``pieces`` have arrived."""
    for piece in pieces:
        yield piece
    raise SourceBrokeError


@final
class Stalling:
    """A file that hands over its pieces, then waits for one that never comes.

    ``stalled`` is set once the reader is waiting, so a test acts at that very moment rather
    than after a delay; ``produced`` counts the pieces handed over so far.
    """

    def __init__(self, *pieces: bytes) -> None:
        self._pieces = pieces
        self.stalled = asyncio.Event()
        self.produced = 0

    async def chunks(self) -> AsyncGenerator[bytes]:
        for piece in self._pieces:
            self.produced += 1
            yield piece
        self.stalled.set()
        _ = await asyncio.Event().wait()
