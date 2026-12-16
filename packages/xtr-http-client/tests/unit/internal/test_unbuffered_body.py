from __future__ import annotations

import os
from typing import TYPE_CHECKING, Self, final

import pytest
from xtr_http_message_contracts import StreamInterface

from xtr_http_client.internal.unbuffered_body import UnbufferedBody

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

pytestmark = pytest.mark.anyio


async def arriving(*pieces: bytes) -> AsyncGenerator[bytes]:
    for piece in pieces:
        yield piece


async def breaking() -> AsyncGenerator[bytes]:
    yield b"abc"
    raise OSError("Connection reset by peer")


@final
class CountingTransfer:
    """A transfer that counts the pieces taken off it and whether it was let go of."""

    def __init__(self, *pieces: bytes) -> None:
        self._pieces = list(pieces)
        self.taken = 0
        self.closed = False

    def __aiter__(self) -> Self:
        return self

    async def __anext__(self) -> bytes:
        if self.taken == len(self._pieces):
            raise StopAsyncIteration
        self.taken += 1
        return self._pieces[self.taken - 1]

    async def aclose(self) -> None:
        self.closed = True


def test_it_is_a_message_body() -> None:
    body: StreamInterface = UnbufferedBody(arriving())
    assert isinstance(body, StreamInterface)


async def test_it_reads_what_the_transfer_produces_as_it_produces_it() -> None:
    body = UnbufferedBody(arriving(b"abc", b"def"))

    assert await body.read(64) == b"abc"
    assert await body.read(64) == b"def"
    assert await body.read(64) == b""


async def test_it_reads_no_more_than_it_was_asked_for() -> None:
    body = UnbufferedBody(arriving(b"abc", b"def"))

    assert await body.read(2) == b"ab"
    assert await body.read(2) == b"c"
    assert await body.read(2) == b"de"
    assert body.tell() == 5


async def test_it_takes_a_piece_off_the_transfer_only_once_the_last_one_is_read() -> None:
    transfer = CountingTransfer(b"abc", b"def")
    body = UnbufferedBody(transfer)

    _ = await body.read(2)
    _ = await body.read(1)

    assert transfer.taken == 1


async def test_it_passes_over_an_empty_piece() -> None:
    body = UnbufferedBody(arriving(b"", b"abc", b""))

    assert await body.read(64) == b"abc"
    assert await body.read(64) == b""


async def test_it_takes_nothing_from_the_transfer_when_nothing_is_asked_for() -> None:
    transfer = CountingTransfer(b"abc")
    body = UnbufferedBody(transfer)

    assert await body.read(0) == b""
    assert transfer.taken == 0
    assert await body.get_contents() == b"abc"


async def test_the_contents_are_the_whole_body_while_none_of_it_has_been_read() -> None:
    body = UnbufferedBody(arriving(b"abc", b"def"))

    assert await body.get_contents() == b"abcdef"
    assert body.eof() is True


async def test_the_whole_body_cannot_be_read_a_second_time() -> None:
    body = UnbufferedBody(arriving(b"abc"))
    _ = await body.get_contents()

    with pytest.raises(RuntimeError, match="read once"):
        _ = await body.get_contents()


async def test_an_empty_body_read_whole_cannot_be_read_whole_again() -> None:
    body = UnbufferedBody(arriving())

    assert await body.get_contents() == b""
    with pytest.raises(RuntimeError, match="read once"):
        _ = await body.get_contents()


async def test_the_whole_body_is_refused_once_some_of_it_was_read_and_the_place_kept() -> None:
    body = UnbufferedBody(arriving(b"abc", b"def"))
    _ = await body.read(2)

    with pytest.raises(RuntimeError, match="read once"):
        _ = await body.get_contents()

    assert await body.read(64) == b"c"
    assert await body.read(64) == b"def"


async def test_it_cannot_be_rewound_and_the_place_is_kept() -> None:
    body = UnbufferedBody(arriving(b"abc"))
    _ = await body.read(1)

    assert body.is_seekable() is False
    with pytest.raises(RuntimeError, match="cannot be rewound"):
        await body.rewind()
    with pytest.raises(RuntimeError, match="cannot be rewound"):
        await body.seek(0, os.SEEK_END)

    assert body.tell() == 1
    assert await body.read(64) == b"bc"


async def test_it_cannot_be_rewound_even_once_it_has_all_arrived() -> None:
    body = UnbufferedBody(arriving(b"abc"))
    _ = await body.get_contents()

    assert body.is_seekable() is False
    with pytest.raises(RuntimeError, match="cannot be rewound"):
        await body.rewind()


async def test_nothing_can_be_written_to_it() -> None:
    body = UnbufferedBody(arriving(b"abc"))

    assert body.is_writable() is False
    with pytest.raises(RuntimeError, match="cannot be written"):
        _ = await body.write(b"abc")


async def test_a_closed_body_cannot_be_read() -> None:
    body = UnbufferedBody(arriving(b"abc"))

    await body.close()

    assert body.is_readable() is False
    with pytest.raises(RuntimeError, match="closed"):
        _ = await body.read(64)
    with pytest.raises(RuntimeError, match="closed"):
        _ = await body.get_contents()


async def test_closing_the_body_lets_go_of_the_transfer_and_what_it_held() -> None:
    transfer = CountingTransfer(b"abc", b"def")
    body = UnbufferedBody(transfer)
    _ = await body.read(1)

    await body.close()

    assert transfer.closed is True
    assert body._piece == b""


async def test_it_knows_its_size_once_it_has_all_arrived() -> None:
    body = UnbufferedBody(arriving(b"abc", b"def"))

    assert body.get_size() is None
    while await body.read(2):
        pass
    assert body.get_size() == 6


async def test_the_cursor_is_at_the_end_only_once_everything_arrived_was_handed_over() -> None:
    body = UnbufferedBody(arriving(b"abc"))

    assert body.eof() is False
    assert await body.read(2) == b"ab"
    assert body.eof() is False
    assert await body.read(64) == b"c"
    assert body.eof() is False
    assert await body.read(64) == b""
    assert body.eof() is True
    assert body.tell() == 3


async def test_what_broke_the_transfer_reaches_the_reader_unchanged() -> None:
    body = UnbufferedBody(breaking())

    assert await body.read(64) == b"abc"
    with pytest.raises(OSError, match="Connection reset by peer"):
        _ = await body.read(64)


def test_it_wraps_no_file_object() -> None:
    assert UnbufferedBody(arriving()).detach() is None


def test_it_describes_itself() -> None:
    body = UnbufferedBody(arriving(b"abc"))

    assert body.get_metadata() == {"mode": "rb", "seekable": False, "eof": False}
    assert body.get_metadata("mode") == "rb"
    assert body.get_metadata("nothing-of-the-sort") is None
