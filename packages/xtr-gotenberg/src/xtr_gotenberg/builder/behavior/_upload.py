"""A file a builder is given, as the upload Gotenberg keys by its name."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, Final, assert_never

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage._file_reference import sanitized_filename

if TYPE_CHECKING:
    from collections.abc import AsyncIterable

__all__ = ["FileSource", "check_file_found", "upload"]

type FileSource = str | os.PathLike[str] | MultipartFile | tuple[str, bytes]
"""A file a builder is given: the path of one, as text or an ``os.PathLike``, found as it is
given and read only as the request goes out; a file described already; or a name and the
bytes it holds."""

_KINDS: Final = (
    "a path (a str, or an os.PathLike such as pathlib.Path), a MultipartFile, or a name with "
    "the bytes the file holds"
)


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
        InvalidBuilderConfigurationError: When ``source`` is none of the kinds of
            :data:`FileSource`, nothing of the name is left once sanitized, or a path names
            no file.
    """
    # The type says what a source is, but a caller the checker does not see may pass
    # anything: what is none of them is refused here, named, rather than fail deep inside.
    if not _is_file_source(source):
        raise _refusal(source)
    match source:
        case MultipartFile():
            return _named(source.content, source.filename, source.content_type)
        case (str() as filename, bytes() as content):
            return _named(content, filename, None)
        case str():
            return _named(Path(source), source, None)
        case os.PathLike():
            return _named(source, os.fspath(source), None)
        case _:  # pragma: no cover -- exhaustive over what a file is given as
            assert_never(source)


def check_file_found(
    content: bytes | os.PathLike[str] | AsyncIterable[bytes], purpose: str
) -> None:
    """Refuse ``content`` when it is a path naming no file.

    Looks at the file system, on the calling thread.

    Args:
        content: What a file is read from.
        purpose: What the file is read for, as the end of a sentence: ``to upload``.

    Raises:
        InvalidBuilderConfigurationError: Naming the path, when it names no file.
    """
    if isinstance(content, os.PathLike) and not Path(content).is_file():
        raise InvalidBuilderConfigurationError(
            f"No file is at {os.fspath(content)!r} {purpose}: give the path of an existing file"
        )


def _is_file_source(source: object) -> bool:
    """Tell whether ``source`` is of a kind :data:`FileSource` names, whatever it was typed as."""
    # A path is one naming its file as text, which is how the file is opened.
    if isinstance(source, os.PathLike):
        return isinstance(os.fspath(source), str)
    match source:
        case MultipartFile() | str() | (str(), bytes()):
            return True
        case _:
            return False


def _refusal(source: object) -> InvalidBuilderConfigurationError:
    """Return the error refusing ``source``, naming what it is, never what it holds."""
    match source:
        case (str() as name, object() as content):
            return InvalidBuilderConfigurationError(
                f"The file {name!r} is given with content of type {type(content).__name__}, "
                f"and a file is given as {_KINDS}: pass bytes (bytes() of a bytearray or a "
                "memoryview, the text encoded)"
            )
        case _:
            return InvalidBuilderConfigurationError(
                f"A file is given as {_KINDS}; {type(source).__name__} given"
            )


def _named(
    content: bytes | os.PathLike[str] | AsyncIterable[bytes], name: str, content_type: str | None
) -> MultipartFile:
    """Return ``content`` as a file named as Gotenberg keys ``name``.

    Raises:
        InvalidBuilderConfigurationError: When nothing of ``name`` is left once sanitized, or
            ``content`` is a path naming no file.
    """
    check_file_found(content, "to upload")
    sanitized = sanitized_filename(name)
    if not sanitized:
        raise InvalidBuilderConfigurationError(
            f"The file {name!r} holds no name once its directories and control characters "
            "are dropped, so Gotenberg could not key it: give it a name such as 'report.pdf'"
        )
    return MultipartFile(content, sanitized, content_type)
