"""The parts a request's form goes out as, read the way the HTTP client reads them to send them."""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterable
from pathlib import Path
from typing import TYPE_CHECKING, assert_never

from xtr_http_client_contracts import InvalidArgumentError

from ._guessed_type import guessed_type
from .recorded_part import RecordedPart

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_client_contracts import MultipartFile

__all__ = ["recorded_parts"]


async def recorded_parts(
    body: Mapping[str, str | tuple[MultipartFile, ...]],
) -> tuple[RecordedPart, ...]:
    """Return the parts ``body`` is sent as, in order, each file read whole.

    A field holding text is a part; each file a field holds is a part of its own, under that
    field. A file is read as the HTTP client reads it to send it — a path in a worker thread,
    an async iterable to its end, so it cannot be sent again — and a path naming no file is
    refused as the client refuses it.

    Args:
        body: The form of a :class:`~xtr_gotenberg.builder.Payload`.

    Returns:
        The parts, in the order of the fields and of the files under each.

    Raises:
        InvalidArgumentError: When a path names no file to read.
    """
    parts: list[RecordedPart] = []
    for name, value in body.items():
        match value:
            case str():
                parts.append(RecordedPart(name, None, None, value))
            case tuple():
                parts += [await _file_part(name, file) for file in value]
            case _:  # pragma: no cover -- exhaustive over what a form field holds
                assert_never(value)

    return tuple(parts)


async def _file_part(name: str, file: MultipartFile) -> RecordedPart:
    """The part sending ``file`` under the field ``name``."""
    content_type = file.content_type or guessed_type(file.filename)

    return RecordedPart(name, file.filename, content_type, await _content(name, file.content))


async def _content(name: str, content: bytes | os.PathLike[str] | AsyncIterable[bytes]) -> bytes:
    """What a file of the field ``name`` holds, read whole."""
    match content:
        case bytes():
            return content
        case os.PathLike():
            return await asyncio.to_thread(_read, name, content)
        case AsyncIterable():
            return b"".join([piece async for piece in content])
        case _:  # pragma: no cover -- exhaustive over what a MultipartFile holds
            assert_never(content)


def _read(name: str, path: os.PathLike[str]) -> bytes:
    """The bytes of the file at ``path``, which must be a file to read.

    Raises:
        InvalidArgumentError: When nothing is there, or what is there is not a file — worded
            as the HTTP client words it, so a test matching it matches either.
    """
    file = Path(path)
    if not file.is_file():
        raise InvalidArgumentError(
            f'Option "body" field "{name}" names no file to read: "{os.fspath(path)}".'
        )

    return file.read_bytes()
