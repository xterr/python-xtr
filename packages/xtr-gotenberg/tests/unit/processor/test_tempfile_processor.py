from __future__ import annotations

import asyncio
import tempfile
from typing import IO, TYPE_CHECKING, assert_type

import pytest

from tests.support.chunk_sources import SourceBrokeError, Stalling, arriving, breaking_after
from xtr_gotenberg.exception import ProcessorError
from xtr_gotenberg.processor import ProcessorInterface, TempfileProcessor

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[IO[bytes]]:
    """Every temporary file made during the test, each kept under the test's own directory."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    made: list[IO[bytes]] = []
    make = tempfile.TemporaryFile

    def recording() -> IO[bytes]:
        file = make()
        made.append(file)
        return file

    monkeypatch.setattr(tempfile, "TemporaryFile", recording)
    return made


def test_it_is_a_processor() -> None:
    assert isinstance(TempfileProcessor(), ProcessorInterface)


@pytest.mark.usefixtures("opened")
async def test_it_makes_an_open_file_holding_the_document() -> None:
    made = await TempfileProcessor().process("report.pdf", arriving(b"%PDF", b"-1.7"))

    with made:
        _ = assert_type(made, IO[bytes])
        assert made.read() == b"%PDF-1.7"


@pytest.mark.usefixtures("opened")
async def test_the_file_is_handed_back_at_its_first_byte() -> None:
    made = await TempfileProcessor().process(None, arriving(b"%PDF", b"-1.7"))

    with made:
        assert made.tell() == 0


async def test_the_file_is_left_open_for_the_caller_to_close(opened: list[IO[bytes]]) -> None:
    made = await TempfileProcessor().process("report.pdf", arriving(b"%PDF"))

    with made:
        assert [file.closed for file in opened] == [False]


async def test_a_transfer_that_breaks_closes_the_file(opened: list[IO[bytes]]) -> None:
    with pytest.raises(SourceBrokeError):
        _ = await TempfileProcessor().process("report.pdf", breaking_after(b"%PDF"))

    assert [file.closed for file in opened] == [True]


async def test_being_cancelled_half_way_closes_the_file(opened: list[IO[bytes]]) -> None:
    source = Stalling(b"%PDF")
    processing = asyncio.ensure_future(TempfileProcessor().process("report.pdf", source.chunks()))
    _ = await source.stalled.wait()

    _ = processing.cancel()

    with pytest.raises(asyncio.CancelledError):
        _ = await processing
    assert [file.closed for file in opened] == [True]


async def test_a_file_that_cannot_be_written_is_a_processor_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    unwritable = tmp_path / "read-only"
    unwritable.touch()
    files: list[IO[bytes]] = []

    def read_only() -> IO[bytes]:
        files.append(unwritable.open("rb"))
        return files[-1]

    monkeypatch.setattr(tempfile, "TemporaryFile", read_only)

    with pytest.raises(ProcessorError) as refused:
        _ = await TempfileProcessor().process("report.pdf", arriving(b"%PDF"))

    assert isinstance(refused.value.__cause__, OSError)
    assert [file.closed for file in files] == [True]
