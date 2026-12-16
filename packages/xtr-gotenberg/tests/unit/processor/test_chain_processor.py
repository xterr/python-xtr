from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, assert_type, final

import pytest

from tests.support.chunk_sources import SourceBrokeError, Stalling, arriving, breaking_after
from xtr_gotenberg.exception import ProcessorError
from xtr_gotenberg.processor import (
    ChainProcessor,
    FileProcessor,
    InMemoryProcessor,
    NullProcessor,
    ProcessorInterface,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from pathlib import Path

pytestmark = pytest.mark.anyio

_PIECES = tuple(bytes([number]) * 1024 for number in range(64))


@final
class _Named:
    """Makes the name it was told the file has."""

    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> str | None:
        async for _ in chunks:
            pass
        return file_name


@final
class _Refusing:
    """Takes the first chunk, then cannot take the file."""

    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> None:
        _ = await anext(chunks)
        raise ProcessorError(f"no room for {file_name}")


@final
class _Sniffing:
    """Looks at the first chunk and is done with the file, leaving the rest unread."""

    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> bytes:
        del file_name
        return await anext(chunks)


@final
class _Held:
    """Reads nothing until it is let go, then everything."""

    def __init__(self) -> None:
        self.released = asyncio.Event()

    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> bytes:
        del file_name
        _ = await self.released.wait()
        return b"".join([chunk async for chunk in chunks])


def _files_under(directory: Path) -> list[Path]:
    return [path for path in directory.rglob("*") if path.is_file()]


async def _settled() -> None:
    """Let every task run as far as it can without anything new arriving."""
    for _ in range(100):
        await asyncio.sleep(0)


def test_it_is_a_processor() -> None:
    assert isinstance(ChainProcessor(NullProcessor()), ProcessorInterface)


async def test_each_processor_gets_the_whole_file(tmp_path: Path) -> None:
    chain = ChainProcessor(FileProcessor(tmp_path), InMemoryProcessor())

    written, held = await chain.process("report.pdf", arriving(*_PIECES))

    assert written == tmp_path / "report.pdf"
    assert (tmp_path / "report.pdf").read_bytes() == held == b"".join(_PIECES)


async def test_it_makes_what_each_processor_made_in_the_order_they_were_given() -> None:
    chain = ChainProcessor(InMemoryProcessor(), NullProcessor(), _Named())

    made = await chain.process("report.pdf", arriving(b"%PDF", b"-1.7"))

    _ = assert_type(made, tuple[object, ...])
    assert made == (b"%PDF-1.7", None, "report.pdf")


async def test_each_processor_is_told_when_the_file_has_no_name() -> None:
    assert await ChainProcessor(_Named(), _Named()).process(None, arriving(b"%PDF")) == (None, None)


async def test_no_processor_at_all_still_reads_the_file_to_its_end() -> None:
    chunks = arriving(b"%PDF", b"-1.7")

    made = await ChainProcessor().process("report.pdf", chunks)

    assert made == ()
    assert [chunk async for chunk in chunks] == []


async def test_a_processor_that_fails_is_reported_as_it_failed(tmp_path: Path) -> None:
    chain = ChainProcessor(FileProcessor(tmp_path), _Refusing())

    with pytest.raises(ProcessorError, match=r"no room for report\.pdf"):
        _ = await chain.process("report.pdf", arriving(*_PIECES))


async def test_a_processor_that_fails_leaves_nothing_of_what_the_others_wrote(
    tmp_path: Path,
) -> None:
    chain = ChainProcessor(FileProcessor(tmp_path), _Refusing(), FileProcessor(tmp_path / "copy"))

    with pytest.raises(ProcessorError):
        _ = await chain.process("report.pdf", arriving(*_PIECES))

    assert _files_under(tmp_path) == []


async def test_processors_failing_at_once_are_all_reported() -> None:
    chain = ChainProcessor(_Refusing(), _Refusing())

    with pytest.raises(ExceptionGroup) as failed:
        _ = await chain.process("report.pdf", arriving(*_PIECES))

    assert [type(failure) for failure in failed.value.exceptions] == [ProcessorError] * 2


async def test_a_transfer_that_breaks_is_reported_as_it_broke(tmp_path: Path) -> None:
    chain = ChainProcessor(FileProcessor(tmp_path), InMemoryProcessor())

    with pytest.raises(SourceBrokeError):
        _ = await chain.process("report.pdf", breaking_after(*_PIECES))

    assert _files_under(tmp_path) == []


async def test_being_cancelled_half_way_cancels_every_processor(tmp_path: Path) -> None:
    source = Stalling(*_PIECES)
    chain = ChainProcessor(FileProcessor(tmp_path), InMemoryProcessor())
    processing = asyncio.ensure_future(chain.process("report.pdf", source.chunks()))
    _ = await source.stalled.wait()

    _ = processing.cancel()

    with pytest.raises(asyncio.CancelledError):
        _ = await processing
    assert _files_under(tmp_path) == []


async def test_the_file_is_read_no_faster_than_the_slowest_processor_takes_it() -> None:
    source = Stalling(*_PIECES)
    held = _Held()
    chain = ChainProcessor(InMemoryProcessor(), held)
    processing = asyncio.ensure_future(chain.process("report.pdf", source.chunks()))

    await _settled()

    # Only a few chunks are ever waiting for the processor that is not reading: the rest of
    # the file stays where it comes from rather than pile up in memory.
    assert 0 < source.produced < len(_PIECES) // 4
    _ = processing.cancel()
    with pytest.raises(asyncio.CancelledError):
        _ = await processing


async def test_a_processor_held_up_for_a_while_still_gets_the_whole_file() -> None:
    held = _Held()
    chain = ChainProcessor(InMemoryProcessor(), held)
    processing = asyncio.ensure_future(chain.process("report.pdf", arriving(*_PIECES)))
    await _settled()

    held.released.set()

    assert await processing == (b"".join(_PIECES), b"".join(_PIECES))


async def test_a_processor_done_before_the_end_does_not_hold_up_the_others() -> None:
    chain = ChainProcessor(_Sniffing(), InMemoryProcessor())

    async with asyncio.timeout(5):
        made = await chain.process("report.pdf", arriving(*_PIECES))

    assert made == (_PIECES[0], b"".join(_PIECES))
