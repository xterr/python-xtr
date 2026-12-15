"""One file a multipart body sends, read only as the body goes out."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Final, final

from .exception import InvalidArgumentError

if TYPE_CHECKING:
    import os
    from collections.abc import AsyncIterable

__all__ = ["MultipartFile"]

# Both separators, whatever the platform: the name is read by the server, not by this
# machine's file system.
_SEPARATORS: Final = ("/", "\\")


@final
@dataclass(frozen=True, slots=True)
class MultipartFile:
    """A file sent as a part of its own: a value of a ``body`` mapping, or an item of a list there.

    Nothing is read when one is made: the part is produced as the body is sent, so a file
    too large to hold is uploaded without being held. A mapping holding one is sent as
    ``multipart/form-data``, the way :class:`RequestOptions
    <xtr_http_client_contracts.request_options.RequestOptions>` describes.

    A path is only ever an ``os.PathLike`` — ``pathlib.Path`` most often — and never a
    string, which could as well be the content itself: a string is refused rather than
    guessed at.

    Attributes:
        content: What the part holds — bytes already in hand; the path of a file read
            when the body goes out, whose size is known before then; or an async
            iterable of bytes, sent as it produces them, which can be produced only
            once and whose size nobody knows in advance.
        filename: The name the part is labelled with: a name, not a path, so it holds
            no path separator of either kind, forward slash or backslash.
        content_type: The part's content type. ``None`` guesses it from ``filename``
            with ``mimetypes.guess_type``, and falls back to
            ``application/octet-stream``.

    Raises:
        InvalidArgumentError: When ``content`` is a string, or ``filename`` is empty
            or holds a path separator.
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
        if not self.filename:
            raise InvalidArgumentError("A multipart file needs a file name, none given.")
        if any(separator in self.filename for separator in _SEPARATORS):
            raise InvalidArgumentError(
                f'The file name of a multipart file names no directory, "{self.filename}" '
                "given; pass the last component of the path alone."
            )
