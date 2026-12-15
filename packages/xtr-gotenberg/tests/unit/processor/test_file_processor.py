from __future__ import annotations

import asyncio
from pathlib import Path
from typing import assert_type

import pytest

from tests.support.chunk_sources import SourceBrokeError, Stalling, arriving, breaking_after
from xtr_gotenberg.exception import ProcessorError
from xtr_gotenberg.processor import FileProcessor, ProcessorInterface

pytestmark = pytest.mark.anyio


def _everything_under(directory: Path) -> list[str]:
    return sorted(str(path.relative_to(directory)) for path in directory.rglob("*"))


def test_it_is_a_processor(tmp_path: Path) -> None:
    assert isinstance(FileProcessor(tmp_path), ProcessorInterface)


async def test_it_writes_the_file_under_its_name_in_the_directory(tmp_path: Path) -> None:
    made = await FileProcessor(tmp_path).process("report.pdf", arriving(b"%PDF", b"-1.7"))

    _ = assert_type(made, Path)
    assert made == tmp_path / "report.pdf"
    assert made.read_bytes() == b"%PDF-1.7"


async def test_nothing_but_the_file_is_left_in_the_directory(tmp_path: Path) -> None:
    _ = await FileProcessor(tmp_path).process("report.pdf", arriving(b"%PDF", b"-1.7"))

    assert _everything_under(tmp_path) == ["report.pdf"]


async def test_a_directory_that_is_not_there_yet_is_made(tmp_path: Path) -> None:
    directory = tmp_path / "invoices" / "2026"

    made = await FileProcessor(directory).process("report.pdf", arriving(b"%PDF"))

    assert made == directory / "report.pdf"
    assert made.read_bytes() == b"%PDF"


async def test_a_file_without_a_name_is_given_one(tmp_path: Path) -> None:
    made = await FileProcessor(tmp_path).process(None, arriving(b"%PDF"))

    assert made.parent == tmp_path
    assert made.read_bytes() == b"%PDF"


async def test_two_files_without_a_name_do_not_share_one(tmp_path: Path) -> None:
    processor = FileProcessor(tmp_path)

    first = await processor.process(None, arriving(b"first"))
    second = await processor.process(None, arriving(b"second"))

    assert (first.read_bytes(), second.read_bytes()) == (b"first", b"second")


async def test_a_name_kept_from_gotenberg_is_written_as_it_is(tmp_path: Path) -> None:
    made = await FileProcessor(tmp_path).process("résumé (2).final.pdf", arriving(b"%PDF"))

    assert made == tmp_path / "résumé (2).final.pdf"
    assert made.read_bytes() == b"%PDF"


async def test_an_earlier_file_of_that_name_is_replaced(tmp_path: Path) -> None:
    _ = (tmp_path / "report.pdf").write_bytes(b"the earlier report, which was longer")

    made = await FileProcessor(tmp_path).process("report.pdf", arriving(b"%PDF"))

    assert made.read_bytes() == b"%PDF"


async def test_a_transfer_that_breaks_leaves_no_part_of_the_file(tmp_path: Path) -> None:
    with pytest.raises(SourceBrokeError):
        _ = await FileProcessor(tmp_path).process("report.pdf", breaking_after(b"%PDF", b"-1"))

    assert _everything_under(tmp_path) == []


async def test_a_transfer_that_breaks_leaves_an_earlier_file_as_it_was(tmp_path: Path) -> None:
    _ = (tmp_path / "report.pdf").write_bytes(b"the earlier report")

    with pytest.raises(SourceBrokeError):
        _ = await FileProcessor(tmp_path).process("report.pdf", breaking_after(b"%PDF"))

    assert _everything_under(tmp_path) == ["report.pdf"]
    assert (tmp_path / "report.pdf").read_bytes() == b"the earlier report"


async def test_being_cancelled_half_way_leaves_no_part_of_the_file(tmp_path: Path) -> None:
    source = Stalling(b"%PDF", b"-1.7")
    processing = asyncio.ensure_future(
        FileProcessor(tmp_path).process("report.pdf", source.chunks())
    )
    _ = await source.stalled.wait()

    _ = processing.cancel()

    with pytest.raises(asyncio.CancelledError):
        _ = await processing
    assert _everything_under(tmp_path) == []


@pytest.mark.parametrize(
    "name",
    ["../report.pdf", "invoices/report.pdf", "/etc/report.pdf", "..", ".", ""],
)
async def test_a_name_that_leads_elsewhere_is_refused_before_anything_is_read(
    tmp_path: Path, name: str
) -> None:
    directory = tmp_path / "documents"
    source = Stalling(b"%PDF")

    with pytest.raises(ProcessorError):
        _ = await FileProcessor(directory).process(name, source.chunks())

    assert source.produced == 0
    assert _everything_under(tmp_path) == []


async def test_a_directory_that_cannot_be_written_to_is_a_processor_error(tmp_path: Path) -> None:
    in_the_way = tmp_path / "documents"
    _ = in_the_way.write_bytes(b"a file where the directory was to be")

    with pytest.raises(ProcessorError) as refused:
        _ = await FileProcessor(in_the_way).process("report.pdf", arriving(b"%PDF"))

    assert isinstance(refused.value.__cause__, OSError)
    assert _everything_under(tmp_path) == ["documents"]
