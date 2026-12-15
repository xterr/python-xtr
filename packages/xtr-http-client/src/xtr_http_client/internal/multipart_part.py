"""One part of a ``multipart/form-data`` body: the header block that names it, and what it holds.

The framing is RFC 7578's: a part opens on a delimiter line made of the boundary, says in a
``Content-Disposition`` header which field it is — and which file, for a file, whose type a
``Content-Type`` header gives — and ends its headers with a blank line. What it holds is
described here, never read: bytes already in hand, a file on disk of the size it had when the
body was put together, a file object the caller opened, or an async iterable, which nobody can
size.
"""

from __future__ import annotations

import asyncio
import io
import mimetypes
import os
import re
import stat
from collections.abc import AsyncIterable, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePath
from typing import BinaryIO, Final, assert_never, cast, final

from xtr_http_client_contracts import MultipartFile

from xtr_http_client.exception import InvalidArgumentError

from .debug_type import debug_type

__all__ = [
    "CRLF",
    "Content",
    "OnDisk",
    "Opened",
    "Part",
    "Scalar",
    "file_label",
    "guessed_type",
    "multipart_files",
    "named_boundary",
    "part_values",
    "parts",
    "size",
]

CRLF: Final = b"\r\n"

# What one part holds; a boolean is an int, written "true" or "false".
_SCALARS: Final = (str, bytes, int, float)

# Read the way a server reads it: a boundary it cannot find here is one it would not use
# either, and the body would then be written with one the caller's header does not describe.
_BOUNDARY: Final = re.compile(r'^multipart/form-data;.*\bboundary=(?:"([^"]+)"|([^;\s"]+))')

# What a quoted header parameter cannot carry as it is.
_ESCAPED: Final = re.compile(r'["\\\x00-\x1f\x7f]')

# What a file with no name of its own is sent as: a server reads a part without a file name
# as a plain value, so a file has to be called something.
_UNNAMED: Final = "unknown"
_OCTET_STREAM: Final = "application/octet-stream"

type Scalar = str | bytes | int | float | None
"""What one plain part holds."""


@final
@dataclass(frozen=True, slots=True)
class OnDisk:
    """A file named by its path, read when the body goes out.

    Attributes:
        path: Where the file is.
        size: Its size when the body was put together, which the body declares.
    """

    path: os.PathLike[str]
    size: int


@final
@dataclass(frozen=True, slots=True)
class Opened:
    """A binary file object the caller opened, read when the body goes out.

    Attributes:
        file: The file.
        size: Its size, when it can seek: it is then read from its start every time the body
            is sent. ``None`` when it cannot, and it is read once, from where it stands.
    """

    file: BinaryIO
    size: int | None


type Content = bytes | OnDisk | Opened | AsyncIterable[bytes]


@final
@dataclass(frozen=True, slots=True)
class Part:
    """One part of the body.

    Attributes:
        name: The field the part is the value of.
        head: Its delimiter line and its headers, down to the blank line ending them.
        content: What it holds.
    """

    name: str
    head: bytes
    content: Content


async def parts(delimiter: bytes, name: str, value: object) -> list[Part]:
    """The parts ``value`` of the field ``name`` is sent as.

    A ``MultipartFile`` is a part, and so is each file of a list of them: every one under
    ``name``, in the list's order, which is how several files go under one field. A path is
    looked at here, in a worker thread, so a file that is not there is refused before any
    part is produced; a file object is measured the same way.

    Raises:
        InvalidArgumentError: Naming the field, for a value no part can hold, a list holding
            a file beside anything else, or a path naming no file to read.
    """
    files = multipart_files(value)
    if files:
        items = _items(value)
        if len(files) != len(items):
            stray = next(item for item in items if not isinstance(item, MultipartFile))
            raise InvalidArgumentError(
                f'Option "body" field "{name}" holds a MultipartFile beside '
                f'"{debug_type(stray)}": a list sends files alone or plain values alone.'
            )

        return [await _file_part(delimiter, name, file) for file in files]
    if isinstance(value, (io.RawIOBase, io.BufferedIOBase)):
        # The standard library's binary file classes are what `BinaryIO` describes, though
        # the two are not declared related.
        file = cast("BinaryIO", cast("object", value))
        measured = await asyncio.to_thread(_measured, file)

        return [Part(name, _head(delimiter, name, file_label(file)), Opened(file, measured))]

    return [
        Part(name, _head(delimiter, name, None), _text(item)) for item in part_values(name, value)
    ]


def size(content: Content) -> int | None:
    """How many bytes ``content`` is, or ``None`` when nobody can tell before it is sent."""
    match content:
        case bytes():
            return len(content)
        case OnDisk(size=known) | Opened(size=known):
            return known
        case AsyncIterable():
            return None
        case _:  # pragma: no cover -- exhaustive over Content
            # A kind of content added without a case fails the type check here.
            assert_never(content)


def part_values(name: str, value: object) -> tuple[Scalar, ...]:
    """The value of each part a plain field is sent as: itself, or one per item of a list.

    A part holds one scalar; anything nested would otherwise fail somewhere a caller cannot
    place, naming no field.

    Raises:
        InvalidArgumentError: Naming the field and the type it was given.
    """
    given = debug_type(value)
    items = _items(value)
    scalars = tuple(item for item in items if item is None or isinstance(item, _SCALARS))
    if len(scalars) == len(items):
        return scalars

    raise InvalidArgumentError(
        f'Option "body" field "{name}" must be a string, a number, a boolean, None or a list '
        f'of them when the body is multipart, "{given}" given.'
    )


def multipart_files(value: object) -> tuple[MultipartFile, ...]:
    """The ``MultipartFile`` values ``value`` holds: itself, or those among a list's items.

    A form holding any is one this client writes out itself, and whether its body can be sent
    again turns on what each of them holds.
    """
    return tuple(item for item in _items(value) if isinstance(item, MultipartFile))


def file_label(file: BinaryIO) -> tuple[str, str]:
    """The file name and the content type the part holding ``file`` is labelled with."""
    name = cast("object", getattr(file, "name", None))
    if isinstance(name, bytes):
        name = os.fsdecode(name)
    filename = PurePath(name).name if isinstance(name, str) and name else _UNNAMED

    return filename, guessed_type(filename)


def guessed_type(filename: str) -> str:
    """The content type a file called ``filename`` is taken to be, bytes when nothing says."""
    return mimetypes.guess_type(filename)[0] or _OCTET_STREAM


def named_boundary(content_type: str) -> str | None:
    """The boundary a ``multipart/form-data`` content type names, or ``None`` for none."""
    found = _BOUNDARY.match(content_type)
    if found is None:
        return None

    return cast("str", found[1] or found[2])


def _items(value: object) -> tuple[object, ...]:
    """What the parts of ``value`` hold: one per item of a list or a tuple, else ``value``."""
    if isinstance(value, (list, tuple)):
        return tuple(cast("Sequence[object]", value))

    return (value,)


async def _file_part(delimiter: bytes, name: str, file: MultipartFile) -> Part:
    """The part sending ``file`` as a value of the field ``name``."""
    label = (file.filename, file.content_type or guessed_type(file.filename))

    return Part(name, _head(delimiter, name, label), await _content(name, file.content))


async def _content(
    name: str,
    content: bytes | os.PathLike[str] | AsyncIterable[bytes],
) -> Content:
    """What a ``MultipartFile`` holds, a path measured on the way."""
    match content:
        case bytes() | AsyncIterable():
            return content
        case os.PathLike():
            return OnDisk(content, await asyncio.to_thread(_file_size, name, content))
        case _:  # pragma: no cover -- exhaustive over what a MultipartFile holds
            assert_never(content)


def _file_size(name: str, path: os.PathLike[str]) -> int:
    """The size of the file at ``path``, which must be one a part can be read from.

    Raises:
        InvalidArgumentError: When nothing is there, or what is there is not a file.
    """
    try:
        found = Path(path).stat()
    except OSError:
        found = None
    if found is None or not stat.S_ISREG(found.st_mode):
        raise InvalidArgumentError(
            f'Option "body" field "{name}" names no file to read: "{os.fspath(path)}".'
        )

    return found.st_size


def _measured(file: BinaryIO) -> int | None:
    """The size of ``file`` from its start, or ``None`` when it cannot seek to find it."""
    if not file.seekable():
        return None

    return file.seek(0, os.SEEK_END)


def _head(delimiter: bytes, name: str, label: tuple[str, str] | None) -> bytes:
    """A part's delimiter line and headers, a file's name and type among them when it is one."""
    lines = [delimiter, b"Content-Disposition: form-data; name=" + _quoted(name)]
    if label is not None:
        filename, content_type = label
        lines[-1] += b"; filename=" + _quoted(filename)
        lines.append(b"Content-Type: " + content_type.encode())

    return CRLF.join([*lines, b"", b""])


def _quoted(value: str) -> bytes:
    """``value`` as a quoted header parameter that cannot end the header it is in.

    A quote and a backslash are escaped with a backslash, as a quoted string escapes them; a
    control character — a line break above all, which would end the header and let the rest
    of the value write headers of its own — is percent-encoded, as RFC 7578 allows for a file
    name. Anything else goes as UTF-8, non-ASCII included, which is what servers read.
    """
    return b'"' + _ESCAPED.sub(_escaped, value).encode() + b'"'


def _escaped(character: re.Match[str]) -> str:
    """One character a quoted parameter cannot carry as it is, in a form it can."""
    found = character[0]
    if found in {'"', "\\"}:
        return "\\" + found

    return f"%{ord(found):02X}"


def _text(value: Scalar) -> bytes:
    """A plain value as the bytes its part holds."""
    match value:
        case None:
            return b""
        case bool():
            return b"true" if value else b"false"
        case bytes():
            return value
        case str() | int() | float():
            return str(value).encode()
        case _:  # pragma: no cover -- exhaustive over Scalar
            assert_never(value)
