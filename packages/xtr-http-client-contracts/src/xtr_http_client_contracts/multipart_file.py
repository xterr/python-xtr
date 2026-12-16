"""One file a multipart body sends, read only as the body goes out."""

from __future__ import annotations

import os
import re
from collections.abc import AsyncIterable
from dataclasses import dataclass, field
from typing import Final, final

from .exception import InvalidArgumentError

__all__ = ["MultipartFile"]

# Both separators, whatever the platform: the name is read by the server, not by this
# machine's file system.
_SEPARATORS: Final = ("/", "\\")

# What the part's Content-Type header cannot carry: the content type is written there as it
# is, so a line break would end the header and let the rest of the value write headers of its
# own.
_CONTROL: Final = re.compile(r"[\x00-\x1f\x7f]")


@final
@dataclass(frozen=True, slots=True)
class MultipartFile:
    """A file sent as a part of its own: a value of a ``body`` mapping, or an item of a list there.

    Nothing is read when one is made: the part is produced as the body is sent, so a file
    too large to hold is uploaded without being held. A mapping holding one is sent as
    ``multipart/form-data``, the way :class:`RequestOptions
    <xtr_http_client_contracts.request_options.RequestOptions>` describes.

    A path is only ever an ``os.PathLike`` naming its file as text — ``pathlib.Path`` most
    often — and never a string, which could as well be the content itself: a string is
    refused rather than guessed at. Bytes are ``bytes`` alone: a ``bytearray`` or a
    ``memoryview`` could still change after the body declared its length, so it is refused
    too — pass ``bytes()`` of it. So is anything else, a file object included.

    Attributes:
        content: What the part holds — bytes already in hand; the path of a file read
            when the body goes out, whose size is known before then; or an async
            iterable of bytes, sent as it produces them, which can be produced only
            once and whose size nobody knows in advance.
        filename: The name the part is labelled with: a name, not a path, so it holds
            no path separator of either kind, forward slash or backslash.
        content_type: The part's content type, holding no control character. ``None``
            guesses it from ``filename`` with ``mimetypes.guess_type``, and falls back to
            ``application/octet-stream``.

    Raises:
        InvalidArgumentError: When ``content`` is none of the three kinds above,
            ``filename`` is empty or holds a path separator, or ``content_type`` holds a
            control character.
    """

    # Left out of repr: bytes in hand may be a private key or a whole document, and a repr
    # ends up in logs and error messages.
    content: bytes | os.PathLike[str] | AsyncIterable[bytes] = field(repr=False)
    filename: str
    content_type: str | None = None

    def __post_init__(self) -> None:
        """Refuse a file that no part could be made of, before any body is built."""
        if isinstance(self.content, str):
            raise InvalidArgumentError(
                f'The content of multipart file "{self.filename}" is a string; pass bytes '
                "to send as they are, or an os.PathLike such as pathlib.Path to send the "
                "file it names."
            )
        if not _holdable(self.content):
            raise InvalidArgumentError(
                f'The content of multipart file "{self.filename}" is '
                f'"{type(self.content).__name__}", which no part can hold; pass bytes (bytes() '
                "of a bytearray or a memoryview), an os.PathLike naming the file as text such "
                "as pathlib.Path, or an async iterable of bytes."
            )
        if not self.filename:
            raise InvalidArgumentError("A multipart file needs a file name, none given.")
        if any(separator in self.filename for separator in _SEPARATORS):
            raise InvalidArgumentError(
                f'The file name of a multipart file names no directory, "{self.filename}" '
                "given; pass the last component of the path alone."
            )
        if self.content_type is not None and _CONTROL.search(self.content_type):
            raise InvalidArgumentError(
                f'The content type of multipart file "{self.filename}" holds a control '
                f"character, {self.content_type!r} given; a line break would end the header "
                "it is written in."
            )


def _holdable(content: object) -> bool:
    """Whether a part can be made of ``content``: bytes, a path naming a file, or an async iterable.

    Bytes are taken as they are and nothing like them is: a bytearray or a memoryview is a
    buffer that can still change after the body has declared its length, and sending it would
    copy it whole. A path is one naming its file as text, which is how the file is opened.
    """
    if isinstance(content, os.PathLike):
        return isinstance(os.fspath(content), str)

    return isinstance(content, (bytes, AsyncIterable))
