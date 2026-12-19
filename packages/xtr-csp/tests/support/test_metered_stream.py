"""The metered stream hands its body out a chunk at a time, counting it, and never whole."""

from __future__ import annotations

import pytest
from xtr_http_message_contracts import StreamInterface

from tests.support.metered_stream import MeteredStream

pytestmark = pytest.mark.anyio


def test_it_is_a_stream() -> None:
    assert isinstance(MeteredStream(b"", 1), StreamInterface)


async def test_a_read_hands_out_no_more_than_a_chunk() -> None:
    stream = MeteredStream(b"abcdefgh", 3)

    assert [await stream.read(100), await stream.read(2)] == [b"abc", b"de"]


async def test_it_counts_what_was_read() -> None:
    stream = MeteredStream(b"abcdefgh", 3)

    _ = await stream.read(100)
    _ = await stream.read(100)

    assert (stream.read_length, stream.tell(), stream.eof()) == (6, 6, False)


async def test_a_read_past_the_end_hands_out_nothing() -> None:
    stream = MeteredStream(b"ab", 3)
    _ = await stream.read(3)

    assert (await stream.read(3), stream.eof()) == (b"", True)


async def test_a_whole_read_fails() -> None:
    with pytest.raises(AssertionError):
        _ = await MeteredStream(b"ab", 1).get_contents()


@pytest.mark.parametrize("move", ["seek", "rewind"])
async def test_it_cannot_be_rewound(move: str) -> None:
    stream = MeteredStream(b"ab", 1)

    with pytest.raises(RuntimeError):
        await (stream.seek(0) if move == "seek" else stream.rewind())

    assert not stream.is_seekable()


async def test_it_cannot_be_written_to() -> None:
    stream = MeteredStream(b"ab", 1)

    with pytest.raises(RuntimeError):
        _ = await stream.write(b"c")

    assert not stream.is_writable()


async def test_it_holds_no_file_and_knows_no_size() -> None:
    stream = MeteredStream(b"ab", 1)
    await stream.close()

    assert (stream.detach(), stream.get_size(), stream.get_metadata(), stream.is_readable()) == (
        None,
        None,
        {},
        True,
    )


def test_it_knows_no_single_metadata_entry() -> None:
    assert MeteredStream(b"", 1).get_metadata("uri") is None
