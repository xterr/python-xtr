"""A file result made up front, for a test standing in for a builder."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_gotenberg.result import GotenbergFileResult

from ._answers import AnsweredFile

if TYPE_CHECKING:
    import os

__all__ = ["mock_file_result"]

_DOCUMENT: Final = "document.pdf"


def mock_file_result(
    content: bytes | os.PathLike[str],
    file_name: str = _DOCUMENT,
    content_type: str | None = None,
) -> GotenbergFileResult:
    """Return what a builder's ``generate()`` hands back when Gotenberg answers with a file.

    The result reads as one of Gotenberg's does: its name, its type and its size are in the
    headers, and the file is read once — processed, read as chunks or passed on as a
    response — then gone. It has no processor, so :meth:`~GotenbergFileResult.process`
    reads the file and makes nothing of it, as a builder given none does.

    Args:
        content: The bytes of the file, or the path of a file to read them from now.
        file_name: The name Gotenberg gave the file.
        content_type: Its type; ``None`` takes the one its name suggests.

    Returns:
        The result, its file not read yet.
    """
    return GotenbergFileResult(AnsweredFile.of(content, file_name, content_type).response())
