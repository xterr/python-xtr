"""A generated file far larger than what may be held is written without being held."""

from __future__ import annotations

import tracemalloc
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from tests.support.streamed_response import streamed
from xtr_gotenberg.processor import FileProcessor
from xtr_gotenberg.result import GotenbergFileResult

if TYPE_CHECKING:
    from collections.abc import Iterator

pytestmark = pytest.mark.anyio

_MEBIBYTE = 1024 * 1024
_PIECE = 64 * 1024
_SIZE = 64 * _MEBIBYTE
_HELD_AT_MOST = 4 * _MEBIBYTE


def _arriving() -> Iterator[bytes]:
    """A file of ``_SIZE`` bytes, each piece made as it is asked for and kept by nobody."""
    for _ in range(_SIZE // _PIECE):
        yield bytes(_PIECE)


async def test_a_large_file_is_written_to_disk_without_being_held_in_memory(
    tmp_path: Path,
) -> None:
    response = streamed(_arriving(), {"Content-Disposition": 'attachment; filename="big.pdf"'})
    result = GotenbergFileResult(response, FileProcessor(tmp_path))

    tracemalloc.start()
    try:
        written = await result.process()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert isinstance(written, Path)
    size = written.stat().st_size
    written.unlink()
    assert size == _SIZE
    assert peak < _HELD_AT_MOST
