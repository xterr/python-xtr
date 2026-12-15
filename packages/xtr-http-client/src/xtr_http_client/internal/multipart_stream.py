"""A ``multipart/form-data`` body, written out while it is sent and never held.

Nothing is held but the piece going out: bytes go as they are, a file is read a piece at a
time in a worker thread so the event loop never waits on a disk, and an async iterable is
passed on as it produces. The parts themselves — how each is framed and what it holds — are
:mod:`xtr_http_client.internal.multipart_part`'s.
"""

from __future__ import annotations

import asyncio
import os
import secrets
from collections.abc import AsyncIterable
from contextlib import aclosing
from pathlib import Path
from typing import TYPE_CHECKING, Final, assert_never, final

from xtr_http_client.exception import TransportError

from .debug_type import debug_type
from .multipart_part import CRLF, OnDisk, Opened, Part, parts, size

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Mapping, Sequence
    from io import BufferedReader

__all__ = ["CHUNK_SIZE", "MultipartStream"]

CHUNK_SIZE: Final = 65536
"""How much of a file is read at once, and how much small pieces are gathered into."""

# Long enough that no two bodies written at once pick the same one by chance.
_BOUNDARY_BYTES: Final = 16


@final
class MultipartStream:
    """The body of a multipart form, produced part by part, in the order of its fields.

    Iterating it writes the body out from the start, reading every file again, so a body
    whose parts can all be read again can be sent again; one holding an async iterable is
    sent once, since what it produced is gone.
    """

    __slots__ = ("_boundary", "_closing", "_parts")

    def __init__(self, boundary: str, body_parts: Sequence[Part]) -> None:
        """Hold the parts of a body written with ``boundary``.

        Args:
            boundary: What separates the parts.
            body_parts: The parts, in order.
        """
        self._boundary = boundary
        self._parts = tuple(body_parts)
        self._closing = b"--" + boundary.encode("latin-1") + b"--" + CRLF

    @classmethod
    async def build(cls, fields: Mapping[str, object], boundary: str | None) -> MultipartStream:
        """The body sending ``fields``, every value a part, written with ``boundary``.

        Args:
            fields: The form, field name to value.
            boundary: The boundary the caller named, or ``None`` for one picked at random.

        Returns:
            The body, nothing of it read yet beyond the size of each file.

        Raises:
            InvalidArgumentError: Naming the field, for a value no part can hold or a path
                naming no file to read — before any part is produced.
        """
        chosen = secrets.token_hex(_BOUNDARY_BYTES) if boundary is None else boundary
        delimiter = b"--" + chosen.encode("latin-1")
        body_parts: list[Part] = []
        for name, value in fields.items():
            body_parts += await parts(delimiter, name, value)

        return cls(chosen, body_parts)

    @property
    def content_type(self) -> str:
        """The content type naming the boundary the body is written with."""
        return f"multipart/form-data; boundary={self._boundary}"

    def content_length(self) -> int | None:
        """How long the body is, or ``None`` when a part's size cannot be known in advance."""
        total = len(self._closing)
        for part in self._parts:
            known = size(part.content)
            if known is None:
                return None
            total += len(part.head) + known + len(CRLF)

        return total

    def __aiter__(self) -> AsyncGenerator[bytes]:
        """The body from its start, small pieces gathered so each write carries something.

        Returns:
            The body, a chunk at a time.
        """
        return self._chunks()

    async def _chunks(self) -> AsyncGenerator[bytes]:
        """The pieces, those smaller than a chunk gathered up to one."""
        pending = bytearray()
        async with aclosing(self._pieces()) as pieces:
            async for piece in pieces:
                if pending and len(pending) + len(piece) > CHUNK_SIZE:
                    yield bytes(pending)
                    pending.clear()
                if len(piece) >= CHUNK_SIZE:
                    yield piece
                else:
                    pending += piece
        if pending:
            yield bytes(pending)

    async def _pieces(self) -> AsyncGenerator[bytes]:
        """Every part's headers, content and line end, then the closing delimiter."""
        for part in self._parts:
            yield part.head
            async with aclosing(_content(part)) as content:
                async for piece in content:
                    yield piece
            yield CRLF
        yield self._closing


async def _content(part: Part) -> AsyncGenerator[bytes]:
    """What ``part`` holds, read as it is asked for."""
    match part.content:
        case bytes() as content:
            yield content
        case OnDisk(path=path):
            async with aclosing(_read(path)) as chunks:
                async for chunk in chunks:
                    yield chunk
        case Opened() as opened:
            async for chunk in _from_file(opened):
                yield chunk
        case AsyncIterable() as produced:
            async for piece in produced:
                yield _checked(part.name, piece)
        case _:  # pragma: no cover -- exhaustive over Content
            assert_never(part.content)


async def _read(path: os.PathLike[str]) -> AsyncGenerator[bytes]:
    """The file at ``path``, a chunk at a time, closed however the reading ends.

    Raises:
        TransportError: When the file cannot be read any more, the body is cut short.
    """
    try:
        file = await asyncio.to_thread(_opened, path)
        with file:
            while chunk := await asyncio.to_thread(file.read, CHUNK_SIZE):
                yield chunk
    except OSError as error:
        raise TransportError(
            f'The file "{os.fspath(path)}" could not be read while the body was sent: '
            f"{error.strerror}."
        ) from error


def _opened(path: os.PathLike[str]) -> BufferedReader:
    """The file at ``path``, opened for reading in a worker thread rather than the loop."""
    return Path(path).open("rb")


async def _from_file(opened: Opened) -> AsyncGenerator[bytes]:
    """A file object, from its start when it can seek, else from where it stands."""
    if opened.size is not None:
        _ = await asyncio.to_thread(opened.file.seek, 0)
    while chunk := await asyncio.to_thread(opened.file.read, CHUNK_SIZE):
        yield chunk


def _checked(name: str, piece: object) -> bytes:
    """A piece an async iterable produced, once it is bytes.

    Raises:
        TransportError: When it is not, rather than the backend tripping over it with an
            error from somewhere a caller cannot place.
    """
    if not isinstance(piece, (bytes, bytearray)):
        raise TransportError(
            f'The multipart file of field "{name}" produced "{debug_type(piece)}", '
            "which is not bytes."
        )

    return bytes(piece)
