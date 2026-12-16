"""A file a builder is given, as the upload Gotenberg keys by its name."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, assert_never

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage._file_reference import sanitized_filename

if TYPE_CHECKING:
    from collections.abc import AsyncIterable

__all__ = ["FileSource", "upload"]

type FileSource = os.PathLike[str] | MultipartFile | tuple[str, bytes]
"""A file a builder is given: the path of one, found as it is given and read only as the
request goes out; a file described already; or a name and the bytes it holds."""


def upload(source: FileSource) -> MultipartFile:
    """Return the file ``source`` stands for, under the name Gotenberg keys its upload by.

    Gotenberg keeps the last segment of a name, drops its control characters and composes it
    to NFC: the file is sent under that name already, so the name a request is checked
    against and refers to it by is the one Gotenberg stores.

    A file read from a path is looked for now, so a path naming none is refused as the
    builder is given it rather than as the request goes out. That looks at the file system on
    the calling thread: from a coroutine, give a builder many paths through
    :func:`asyncio.to_thread`.

    Raises:
        InvalidBuilderConfigurationError: When nothing of the name is left once sanitized,
            or a path names no file.
    """
    match source:
        case MultipartFile():
            return _named(source.content, source.filename, source.content_type)
        case (str() as filename, bytes() as content):
            return _named(content, filename, None)
        case os.PathLike():
            return _named(source, os.fspath(source), None)
        case _:  # pragma: no cover -- exhaustive over what a file is given as
            assert_never(source)


def _named(
    content: bytes | os.PathLike[str] | AsyncIterable[bytes], name: str, content_type: str | None
) -> MultipartFile:
    """Return ``content`` as a file named as Gotenberg keys ``name``.

    Raises:
        InvalidBuilderConfigurationError: When nothing of ``name`` is left once sanitized, or
            ``content`` is a path naming no file.
    """
    if isinstance(content, os.PathLike) and not Path(content).is_file():
        raise InvalidBuilderConfigurationError(
            f"No file is at {os.fspath(content)!r} to upload: give the path of an existing file"
        )
    sanitized = sanitized_filename(name)
    if not sanitized:
        raise InvalidBuilderConfigurationError(
            f"The file {name!r} holds no name once its directories and control characters "
            "are dropped, so Gotenberg could not key it: give it a name such as 'report.pdf'"
        )
    return MultipartFile(content, sanitized, content_type)
