from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, final

import pytest
from xtr_http_message_contracts import StreamInterface

from tests.support.chunk_sources import SourceBrokeError, arriving, breaking_after
from xtr_gotenberg.result._chunk_stream import ChunkStream

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

pytestmark = pytest.mark.anyio


@final
class _Held:
    """A file whose source holds something open until it is done with, however that ends."""

    def __init__(self, *pieces: bytes) -> None:
        self._pieces = pieces
        self.stalled = asyncio.Event()
        self.let_go_of = False

    async def chunks(self) -> AsyncGenerator[bytes]:
        """The pieces, then the end of the file."""
        try:
            for piece in self._pieces:
                yield piece
        finally:
            self.let_go_of = True

    async def stalling_chunks(self) -> AsyncGenerator[bytes]:
        """The pieces, then a wait for one that never comes."""
        try:
            for piece in self._pieces:
                yield piece
            self.stalled.set()
            _ = await asyncio.Event().wait()
        finally:
            self.let_go_of = True


def test_it_is_a_stream() -> None:
    assert isinstance(ChunkStream(arriving()), StreamInterface)


async def test_it_reads_the_file_in_the_order_it_arrives() -> None:
    stream = ChunkStream(arriving(b"%PDF", b"-1.7"))

    assert [await stream.read(64), await stream.read(64), await stream.read(64)] == [
        b"%PDF",
        b"-1.7",
        b"",
    ]


async def test_a_read_hands_over_no_more_than_was_asked_for() -> None:
    stream = ChunkStream(arriving(b"%PDF-1.7", b"\n"))

    read = [await stream.read(3) for _ in range(5)]

    assert read == [b"%PD", b"F-1", b".7", b"\n", b""]


async def test_reading_past_the_end_keeps_answering_with_nothing() -> None:
    stream = ChunkStream(arriving(b"%PDF"))
    _ = await stream.read(64)
    _ = await stream.read(64)

    assert await stream.read(64) == b""


async def test_the_whole_file_can_be_read_in_one_go() -> None:
    assert await ChunkStream(arriving(b"%PDF", b"-1.7")).get_contents() == b"%PDF-1.7"


async def test_it_says_how_far_it_was_read_and_whether_that_is_the_end() -> None:
    stream = ChunkStream(arriving(b"%PDF", b"-1.7"))
    before = (stream.tell(), stream.eof())
    _ = await stream.read(3)
    midway = (stream.tell(), stream.eof())
    _ = await stream.get_contents()

    assert (before, midway, (stream.tell(), stream.eof())) == ((0, False), (3, False), (8, True))


def test_it_is_read_forward_and_never_written() -> None:
    stream = ChunkStream(arriving(b"%PDF"))

    assert (stream.is_readable(), stream.is_seekable(), stream.is_writable()) == (
        True,
        False,
        False,
    )
    assert (stream.get_size(), stream.detach(), stream.get_metadata("uri")) == (None, None, None)
    assert stream.get_metadata() == {"mode": "rb", "seekable": False, "eof": False}


async def test_it_cannot_be_rewound_moved_in_or_written_to() -> None:
    stream = ChunkStream(arriving(b"%PDF"))

    with pytest.raises(RuntimeError):
        await stream.rewind()
    with pytest.raises(RuntimeError):
        await stream.seek(2)
    with pytest.raises(RuntimeError):
        _ = await stream.write(b"more")


async def test_reading_the_last_of_the_file_lets_go_of_its_source() -> None:
    held = _Held(b"%PDF")
    stream = ChunkStream(held.chunks())
    _ = await stream.read(64)
    still_held = not held.let_go_of

    _ = await stream.read(64)

    assert (still_held, held.let_go_of) == (True, True)


async def test_closing_it_half_way_lets_go_of_its_source() -> None:
    held = _Held(b"%PDF")
    stream = ChunkStream(held.stalling_chunks())
    _ = await stream.read(64)

    await stream.close()

    assert held.let_go_of
    assert not stream.is_readable()


async def test_nothing_is_read_from_it_once_it_is_closed() -> None:
    stream = ChunkStream(arriving(b"%PDF"))
    await stream.close()

    with pytest.raises(RuntimeError):
        _ = await stream.read(64)


async def test_a_read_cancelled_while_it_waits_lets_go_of_its_source() -> None:
    held = _Held(b"%PDF")
    stream = ChunkStream(held.stalling_chunks())
    _ = await stream.read(64)
    reading = asyncio.ensure_future(stream.read(64))
    _ = await held.stalled.wait()

    _ = reading.cancel()

    with pytest.raises(asyncio.CancelledError):
        _ = await reading
    assert held.let_go_of


async def test_a_transfer_that_breaks_is_reported_as_it_broke() -> None:
    stream = ChunkStream(breaking_after(b"%PDF"))
    _ = await stream.read(64)

    with pytest.raises(SourceBrokeError):
        _ = await stream.read(64)
