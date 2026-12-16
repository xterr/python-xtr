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
    from typing import BinaryIO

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
        case OnDisk() as on_disk:
            async with aclosing(_read(on_disk)) as chunks:
                async for chunk in chunks:
                    yield chunk
        case Opened() as opened:
            async for chunk in _from_file(part.name, opened):
                yield chunk
        case AsyncIterable() as produced:
            async for piece in produced:
                yield _checked(part.name, piece)
        case _:  # pragma: no cover -- exhaustive over Content
            assert_never(part.content)


async def _read(on_disk: OnDisk) -> AsyncGenerator[bytes]:
    """The file ``on_disk`` names, a chunk at a time, closed however the reading ends.

    Raises:
        TransportError: When the file cannot be read any more, or is no longer the size the
            body declared for it, the body is cut short.
    """
    path = os.fspath(on_disk.path)
    try:
        file = await asyncio.to_thread(_opened, on_disk.path)
        with file:
            async with aclosing(_declared(file, on_disk.size, f'file "{path}"')) as chunks:
                async for chunk in chunks:
                    yield chunk
    except OSError as error:
        raise TransportError(
            f'The file "{path}" could not be read while the body was sent: {error.strerror}.'
        ) from error


def _opened(path: os.PathLike[str]) -> BufferedReader:
    """The file at ``path``, opened for reading in a worker thread rather than the loop."""
    return Path(path).open("rb")


async def _from_file(name: str, opened: Opened) -> AsyncGenerator[bytes]:
    """A file object: from its start when it can seek, else from where it stands to its end.

    Raises:
        TransportError: When one that can seek is no longer the size the body declared for it.
    """
    if opened.size is None:
        while chunk := await asyncio.to_thread(opened.file.read, CHUNK_SIZE):
            yield chunk
    else:
        _ = await asyncio.to_thread(opened.file.seek, 0)
        what = f'file object of field "{name}"'
        async with aclosing(_declared(opened.file, opened.size, what)) as chunks:
            async for chunk in chunks:
                yield chunk


async def _declared(file: BinaryIO, size: int, what: str) -> AsyncGenerator[bytes]:
    """``size`` bytes of ``file`` from where it stands: what the body's length counted for it.

    That length was worked out when the body was put together. A file that has changed size
    since would send more or fewer bytes than the length says, and the transfer would break
    with the backend's error, naming neither the file nor the reason: so no more than ``size``
    is read, and a file holding any other amount fails here, naming itself.

    Raises:
        TransportError: When the file holds fewer than ``size`` bytes, or more.
    """
    left = size
    while left and (chunk := await asyncio.to_thread(file.read, min(left, CHUNK_SIZE))):
        left -= len(chunk)
        yield chunk
    now = size - left if left else await asyncio.to_thread(file.seek, 0, os.SEEK_END)
    if now != size:
        raise TransportError(
            f"The {what} changed size after the body was put together: it was {size} bytes, "
            f"and is {now} now."
        )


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
