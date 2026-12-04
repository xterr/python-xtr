"""Translations stored as a compiled gettext MO file."""

# The reading follows code copyright (c) 2010, Union of RAD (Lithium); its copyright line is
# in this package's LICENSE.

from __future__ import annotations

import struct
from typing import TYPE_CHECKING, Final, cast, final, override

from xtr_translation.exception import InvalidResourceError, NotFoundResourceError

from ._c_escapes import strip_c_slashes
from .file_loader import FileLoader

if TYPE_CHECKING:
    from pathlib import Path

__all__ = ["MoFileLoader"]


@final
class MoFileLoader(FileLoader):
    """Loads the messages of a compiled gettext MO file, whichever byte order it was written in.

    An entry with plural forms loads as one message: ``id|plural id`` translated by its forms
    joined with ``|``. C-style escapes in the texts are read. The header (the entry with an
    empty id) and entries with an empty text are skipped. Ids and texts are read as UTF-8.

    A file too short for its header, with another magic number, or whose tables or strings
    point past its end is refused.
    """

    __slots__: tuple[str, ...] = ()

    MO_LITTLE_ENDIAN_MAGIC: Final = 0x950412DE
    """The magic number, as read from a file written little-endian."""

    MO_BIG_ENDIAN_MAGIC: Final = 0xDE120495
    """The magic number read little-endian from a file written big-endian."""

    MO_HEADER_SIZE: Final = 28
    """The size of the header of a file, in bytes."""

    @override
    def _load_resource(self, path: Path) -> object:
        try:
            data = path.read_bytes()
        except OSError as error:
            msg = f'Error opening file "{path}".'
            raise NotFoundResourceError(msg) from error
        order = self._byte_order(path, data)
        # The revision, the size and the offset of the hash table are not needed to read it.
        _, count, ids_offset, texts_offset, _, _ = _numbers(struct.Struct(f"{order}6I"), data, 4)
        pair = struct.Struct(f"{order}2I")
        # Checked once, so a count the file cannot hold is refused before anything is read.
        for table in (ids_offset, texts_offset):
            _ = _bytes(path, data, table, count * 8)
        messages: dict[str, str] = {}
        for index in range(count):
            id_length, id_offset = _numbers(pair, data, ids_offset + index * 8)
            if id_length < 1:
                continue
            singular, separator, plurals = _bytes(path, data, id_offset, id_length).partition(b"\0")
            if not singular:
                continue
            message_id = singular
            if separator:
                message_id += b"|" + plurals.split(b"\0")[0]
            text_length, text_offset = _numbers(pair, data, texts_offset + index * 8)
            if text_length < 1:
                continue
            text = _bytes(path, data, text_offset, text_length)
            messages[_decode(path, message_id)] = _decode(
                path, strip_c_slashes(text.replace(b"\0", b"|"))
            )
        return {message_id: text for message_id, text in messages.items() if text}

    def _byte_order(self, path: Path, data: bytes) -> str:
        """Return the :mod:`struct` byte order the file was written in, from its magic number."""
        if len(data) < self.MO_HEADER_SIZE:
            msg = f'The file "{path}" is not a compiled gettext file: it is too short.'
            raise InvalidResourceError(msg)
        match _numbers(struct.Struct("<I"), data, 0)[0]:
            case self.MO_LITTLE_ENDIAN_MAGIC:
                return "<"
            case self.MO_BIG_ENDIAN_MAGIC:
                return ">"
            case _:
                msg = f'The file "{path}" is not a compiled gettext file: unknown magic number.'
                raise InvalidResourceError(msg)


def _bytes(path: Path, data: bytes, offset: int, length: int) -> bytes:
    """Return the ``length`` bytes of ``data`` from ``offset``, all of which must exist."""
    if offset + length > len(data):
        msg = f'The file "{path}" is not a compiled gettext file: it points past the end.'
        raise InvalidResourceError(msg)
    return data[offset : offset + length]


def _numbers(layout: struct.Struct, data: bytes, offset: int) -> tuple[int, ...]:
    """Return the unsigned numbers ``layout`` reads from ``data`` at ``offset``."""
    return cast("tuple[int, ...]", layout.unpack_from(data, offset))


def _decode(path: Path, text: bytes) -> str:
    try:
        return text.decode()
    except UnicodeDecodeError as error:
        msg = f'The file "{path}" holds text that is not UTF-8: {error}.'
        raise InvalidResourceError(msg) from error
