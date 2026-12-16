from __future__ import annotations

from typing import assert_type

import pytest

from tests.support.chunk_sources import SourceBrokeError, arriving, breaking_after
from xtr_gotenberg.processor import NullProcessor, ProcessorInterface

pytestmark = pytest.mark.anyio


def test_it_is_a_processor() -> None:
    assert isinstance(NullProcessor(), ProcessorInterface)


async def test_it_makes_nothing_of_the_file() -> None:
    made = await NullProcessor().process("report.pdf", arriving(b"%PDF", b"-1.7"))

    _ = assert_type(made, None)
    assert made is None


async def test_it_reads_the_file_to_its_end() -> None:
    chunks = arriving(b"%PDF", b"-1.7")

    await NullProcessor().process(None, chunks)

    # Nothing is left to hand over: the transfer was let run to its end, which is what
    # frees the connection it came through.
    assert [chunk async for chunk in chunks] == []


async def test_a_transfer_that_breaks_is_reported_as_it_broke() -> None:
    with pytest.raises(SourceBrokeError):
        await NullProcessor().process("report.pdf", breaking_after(b"%PDF"))
