"""A message body read once, straight off the transfer, and kept nowhere."""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING, Final, Protocol, final

if TYPE_CHECKING:
    from collections.abc import Awaitable
    from typing import BinaryIO

__all__ = ["UnbufferedBody"]

# Asking for more than any piece holds hands each piece over whole, as it arrived, rather
# than cut into copies that are then joined into another.
_WHOLE_PIECE: Final = sys.maxsize

_CLOSED: Final = "The response body is closed."
_READ_ONCE: Final = (
    "The response body has already been read from: a body that is not kept is read once, "
    "and cannot be read whole again."
)
_NOT_SEEKABLE: Final = (
    "The response body cannot be rewound: it is read once, as the transfer produces it, "
    "and kept nowhere."
)


class _TransferInterface(Protocol):
    """The transfer a body comes off: its pieces in order, and a way to let go of it."""

    def __anext__(self) -> Awaitable[bytes]:
        """Return the next piece; ending is how the transfer says it is complete."""
        ...

    def aclose(self) -> Awaitable[None]:
        """Let go of whatever the transfer was holding open."""
        ...


@final
class UnbufferedBody:
    """The body of a response asked not to be kept, read forward and once.

    A body kept for a second read is held somewhere — in memory, then in a
    temporary file — which is what a download too large for either cannot
    afford. This one holds nothing but the piece the transfer last produced,
    until the reader has had all of it: a read hands over what arrives next,
    and what it handed over is gone.

    So the whole body is there to be read in one go only while none of it has
    been, and the cursor never moves back. A whole read refused, or a rewind,
    leaves the reader where it was, so a caller that tried can carry on
    reading forward.

    The transfer is let go of when it ends — which is what reading the last of
    it does — or when the body is closed, whichever comes first.

    Writing is not part of it: the bytes come from the far end.
    """

    __slots__ = (
        "_closed",
        "_complete",
        "_offset",
        "_piece",
        "_position",
        "_received",
        "_source",
        "_started",
    )

    def __init__(self, source: _TransferInterface) -> None:
        """Hold onto the transfer this body comes out of.

        Args:
            source: The pieces of the body, in the order they arrive. Ending
                is how it says the transfer is complete. Whatever else it
                raises is left alone: what a broken transfer means for a
                response is the response's to decide, not the body's.
        """
        self._source = source
        self._piece = b""
        self._offset = 0
        self._position = 0
        self._received = 0
        self._started = False
        self._complete = False
        self._closed = False

    async def close(self) -> None:
        """Let go of the body and the transfer behind it.

        Nothing can be read from it afterwards.
        """
        self._closed = True
        self._piece = b""
        self._offset = 0

        await self._source.aclose()

    def detach(self) -> BinaryIO | None:
        """Return nothing: there is no file object behind a body that is not kept."""
        return None

    def get_size(self) -> int | None:
        """Return the size of the body, which is known once all of it has arrived."""
        if not self._complete:
            return None
        return self._received

    def tell(self) -> int:
        """Return how many bytes of the body have been handed over."""
        return self._position

    def eof(self) -> bool:
        """Tell whether every byte of a body that has all arrived has been handed over."""
        return self._complete and self._offset >= len(self._piece)

    def is_seekable(self) -> bool:
        """Say no: what has been read is gone."""
        return False

    async def seek(self, offset: int, whence: int = os.SEEK_SET) -> None:
        """Refuse to move the cursor, leaving it where it was.

        Raises:
            RuntimeError: Always.
        """
        del offset, whence
        raise RuntimeError(_NOT_SEEKABLE)

    async def rewind(self) -> None:
        """Refuse to go back to the first byte, leaving the cursor where it was.

        Raises:
            RuntimeError: Always.
        """
        await self.seek(0)

    def is_writable(self) -> bool:
        """Say no: the bytes of a response come from the far end."""
        return False

    async def write(self, data: bytes) -> int:
        """Refuse to write.

        Raises:
            RuntimeError: Always.
        """
        del data
        raise RuntimeError("A response body cannot be written to.")

    def is_readable(self) -> bool:
        """Tell whether the body can still be read."""
        return not self._closed

    async def read(self, length: int) -> bytes:
        """Read up to ``length`` bytes of what arrives next.

        Takes a piece off the transfer once the last one has been handed over
        whole, then hands over what is there — which may be less than was
        asked for, because waiting for the next piece would hold up a reader
        that has something to do with this one.

        Returns:
            What was read, or empty bytes once the body is exhausted.

        Raises:
            RuntimeError: When the body has been closed.
        """
        if self._closed:
            raise RuntimeError(_CLOSED)
        if length <= 0:
            return b""

        self._started = True
        while self._offset >= len(self._piece) and not self._complete:
            await self._receive()

        taken = self._piece[self._offset : self._offset + length]
        self._offset += len(taken)
        self._position += len(taken)
        if self._offset >= len(self._piece):
            # Handed over whole: the reader holds it now, and nothing here has to.
            self._piece = b""
            self._offset = 0

        return taken

    async def get_contents(self) -> bytes:
        """Read the whole of the body, when none of it has been read yet.

        Returns:
            Every byte of the body.

        Raises:
            RuntimeError: When the body has been closed, or has already been
                read from — whole or in part — since what was read is gone.
        """
        if self._closed:
            raise RuntimeError(_CLOSED)
        if self._started:
            raise RuntimeError(_READ_ONCE)

        pieces: list[bytes] = []
        while piece := await self.read(_WHOLE_PIECE):
            pieces.append(piece)

        return b"".join(pieces)

    def get_metadata(self, key: str | None = None) -> object:
        """Return what this body knows about itself, or one entry of it."""
        metadata: dict[str, object] = {
            "mode": "rb",
            "seekable": False,
            "eof": self.eof(),
        }
        if key is None:
            return metadata
        return metadata.get(key)

    async def _receive(self) -> None:
        """Take the next piece off the transfer, in place of the one handed over."""
        try:
            piece = await anext(self._source)
        except StopAsyncIteration:
            self._complete = True
            return

        self._received += len(piece)
        self._piece = piece
        self._offset = 0
