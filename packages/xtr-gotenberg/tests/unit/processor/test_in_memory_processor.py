from __future__ import annotations

from typing import assert_type

import pytest

from tests.support.chunk_sources import SourceBrokeError, arriving, breaking_after
from xtr_gotenberg.processor import InMemoryProcessor, ProcessorInterface

pytestmark = pytest.mark.anyio


def test_it_is_a_processor() -> None:
    assert isinstance(InMemoryProcessor(), ProcessorInterface)


async def test_it_makes_the_bytes_of_the_file() -> None:
    made = await InMemoryProcessor().process("report.pdf", arriving(b"%PDF", b"-1.7", b"\n"))

    _ = assert_type(made, bytes)
    assert made == b"%PDF-1.7\n"


async def test_a_file_with_nothing_in_it_is_no_bytes() -> None:
    assert await InMemoryProcessor().process(None, arriving()) == b""


async def test_a_transfer_that_breaks_is_reported_as_it_broke() -> None:
    with pytest.raises(SourceBrokeError):
        _ = await InMemoryProcessor().process("report.pdf", breaking_after(b"%PDF"))
