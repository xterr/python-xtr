"""A request body arriving a few bytes a read, as off a socket, counting how much was read."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, final, override

from xtr_http_message_contracts import StreamInterface

if TYPE_CHECKING:
    from typing import BinaryIO

__all__ = ["MeteredStream"]


@final
class MeteredStream(StreamInterface):
    """Hands ``content`` out at most ``chunk_length`` bytes a read, and never whole.

    Like a wire, it cannot be rewound and its size is unknown. A whole read
    fails the test outright: what reads it must take it a chunk at a time,
    and :attr:`read_length` tells how far it got.
    """

    def __init__(self, content: bytes, chunk_length: int) -> None:
        self._content = content
        self._chunk_length = chunk_length
        self.read_length = 0

    @override
    async def close(self) -> None:
        """Hold nothing open."""

    @override
    def detach(self) -> BinaryIO | None:
        return None

    @override
    def get_size(self) -> int | None:
        return None

    @override
    def tell(self) -> int:
        return self.read_length

    @override
    def eof(self) -> bool:
        return self.read_length == len(self._content)

    @override
    def is_seekable(self) -> bool:
        return False

    @override
    async def seek(self, offset: int, whence: int = os.SEEK_SET) -> None:
        raise RuntimeError("a body arriving off a wire cannot be rewound")

    @override
    async def rewind(self) -> None:
        raise RuntimeError("a body arriving off a wire cannot be rewound")

    @override
    def is_writable(self) -> bool:
        return False

    @override
    async def write(self, data: bytes) -> int:
        raise RuntimeError("a request body is not written to")

    @override
    def is_readable(self) -> bool:
        return True

    @override
    async def read(self, length: int) -> bytes:
        start = self.read_length
        chunk = self._content[start : start + min(length, self._chunk_length)]
        self.read_length += len(chunk)
        return chunk

    @override
    async def get_contents(self) -> bytes:
        raise AssertionError("the body was read whole, not a chunk at a time")

    @override
    def get_metadata(self, key: str | None = None) -> object:
        return {} if key is None else None
