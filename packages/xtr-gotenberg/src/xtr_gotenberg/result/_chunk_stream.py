"""A generated file, as the stream an HTTP message carries its body in."""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING, Final, final

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

__all__ = ["ChunkStream"]

_CLOSED: Final = "The file is closed."
_READ_ONCE: Final = "The file is read once, as it arrives, and kept nowhere: it cannot be rewound."
_NOT_WRITABLE: Final = "A file Gotenberg made cannot be written to."


@final
class ChunkStream:
    """The chunks of a generated file, read as the body of an HTTP message.

    A web framework sends a message by reading its body a measured amount at a time, where a
    file arrives in chunks of whatever size the transfer produced. This reads the one as the
    other: forward, once, holding no more than the chunk being handed over.

    What the chunks come from is let go of when the last of them is read, when the stream is
    closed, and when a read is cancelled while it waits — and, should whoever was reading
    simply stop, once the stream is collected, since the chunks are an async generator.
    """

    __slots__ = ("_chunks", "_closed", "_ended", "_pending", "_position")

    def __init__(self, chunks: AsyncGenerator[bytes]) -> None:
        """Read the file from ``chunks``.

        Args:
            chunks: The file, in the order it arrives. Closing it lets go of where it comes
                from.
        """
        self._chunks = chunks
        self._pending = b""
        self._position = 0
        self._ended = False
        self._closed = False

    async def close(self) -> None:
        """Let go of the file and of where it comes from; nothing is read from it afterwards."""
        self._closed = True
        self._pending = b""

        await self._chunks.aclose()

    def detach(self) -> None:
        """Return nothing: there is no file object behind a file still arriving."""

    def get_size(self) -> None:
        """Return nothing: how large the file is, is known once all of it has arrived."""

    def tell(self) -> int:
        """Return how many bytes of the file have been handed over."""
        return self._position

    def eof(self) -> bool:
        """Tell whether every byte of the file has been handed over."""
        return self._ended and not self._pending

    def is_seekable(self) -> bool:
        """Say no: what has been read is gone."""
        return False

    async def seek(self, offset: int, whence: int = os.SEEK_SET) -> None:
        """Refuse to move in the file.

        Raises:
            RuntimeError: Always.
        """
        del offset, whence
        raise RuntimeError(_READ_ONCE)

    async def rewind(self) -> None:
        """Refuse to go back to the first byte.

        Raises:
            RuntimeError: Always.
        """
        await self.seek(0)

    def is_writable(self) -> bool:
        """Say no: the bytes come from Gotenberg."""
        return False

    async def write(self, data: bytes) -> int:
        """Refuse to write.

        Raises:
            RuntimeError: Always.
        """
        del data
        raise RuntimeError(_NOT_WRITABLE)

    def is_readable(self) -> bool:
        """Tell whether the file can still be read."""
        return not self._closed

    async def read(self, length: int) -> bytes:
        """Read up to ``length`` bytes of what arrives next.

        Returns:
            What was read — less than asked for when the chunk at hand holds less — or
            empty bytes once the file has been read to its end.

        Raises:
            RuntimeError: When the stream has been closed.
        """
        if self._closed:
            raise RuntimeError(_CLOSED)

        while not self._pending and not self._ended:
            try:
                self._pending = await anext(self._chunks)
            except StopAsyncIteration:
                self._ended = True

        taken, self._pending = self._pending[:length], self._pending[length:]
        self._position += len(taken)

        return taken

    async def get_contents(self) -> bytes:
        """Read what is left of the file, to its end.

        Returns:
            Every byte not read yet.

        Raises:
            RuntimeError: When the stream has been closed.
        """
        pieces: list[bytes] = []
        while piece := await self.read(sys.maxsize):
            pieces.append(piece)

        return b"".join(pieces)

    def get_metadata(self, key: str | None = None) -> object:
        """Return what the stream knows about itself, or one entry of it."""
        metadata: dict[str, object] = {"mode": "rb", "seekable": False, "eof": self.eof()}
        if key is None:
            return metadata

        return metadata.get(key)
