from __future__ import annotations

from contextlib import aclosing
from typing import TYPE_CHECKING, assert_type, final

import pytest

from tests.support.streamed_response import is_let_go_of, streamed
from xtr_gotenberg.exception import ClientError, ProcessorError
from xtr_gotenberg.processor import InMemoryProcessor
from xtr_gotenberg.result import AbstractResult, GotenbergFileResult
from xtr_gotenberg.value_object.version import Version

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Callable

pytestmark = pytest.mark.anyio

_NAMED = {"Content-Disposition": 'attachment; filename="report.pdf"'}


@final
class _Recording:
    """Keeps what it was handed, and makes a receipt of it."""

    def __init__(self) -> None:
        self.files: list[tuple[str | None, bytes]] = []

    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> str:
        self.files.append((file_name, b"".join([chunk async for chunk in chunks])))
        return f"kept {file_name}"


@final
class _Refusing:
    """Takes the first chunk, then cannot take the file."""

    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> None:
        del file_name
        _ = await anext(chunks)
        raise ProcessorError("no room left")


@final
class _Unread:
    """Makes something of the file without reading any of it."""

    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> str | None:
        del chunks
        return file_name


def test_it_is_a_result() -> None:
    assert isinstance(GotenbergFileResult(streamed()), AbstractResult)


async def test_the_processor_is_handed_the_file_and_its_name() -> None:
    processor = _Recording()
    result = GotenbergFileResult(streamed([b"%PDF", b"-1.7"], _NAMED), processor)

    _ = await result.process()

    assert processor.files == [("report.pdf", b"%PDF-1.7")]


async def test_processing_makes_what_the_processor_made() -> None:
    result = GotenbergFileResult(streamed(headers=_NAMED), _Recording())

    made = await result.process()

    _ = assert_type(made, object)
    assert made == "kept report.pdf"


async def test_a_file_gotenberg_gave_no_name_is_processed_without_one() -> None:
    processor = _Recording()

    _ = await GotenbergFileResult(streamed(b"%PDF"), processor).process()

    assert processor.files == [(None, b"%PDF")]


async def test_without_a_processor_the_file_is_read_and_nothing_is_made_of_it() -> None:
    response = streamed([b"%PDF", b"-1.7"])

    made = await GotenbergFileResult(response).process()

    assert made is None
    assert response.get_body().tell() == len(b"%PDF-1.7")


async def test_the_answer_is_let_go_of_once_the_file_is_processed() -> None:
    response = streamed()

    _ = await GotenbergFileResult(response, InMemoryProcessor()).process()

    assert is_let_go_of(response)


async def test_the_answer_is_let_go_of_when_the_processor_fails() -> None:
    response = streamed([b"%PDF", b"-1.7"])

    with pytest.raises(ProcessorError, match="no room left"):
        _ = await GotenbergFileResult(response, _Refusing()).process()

    assert is_let_go_of(response)


async def test_the_answer_is_let_go_of_when_the_processor_reads_none_of_it() -> None:
    response = streamed(headers=_NAMED)

    made = await GotenbergFileResult(response, _Unread()).process()

    assert made == "report.pdf"
    assert is_let_go_of(response)


async def test_the_chunks_are_the_file_in_the_order_it_arrives() -> None:
    result = GotenbergFileResult(streamed([b"%PDF", b"-1.7", b"\n"]))

    assert [chunk async for chunk in result.chunks()] == [b"%PDF", b"-1.7", b"\n"]


async def test_the_answer_is_let_go_of_once_the_last_chunk_is_read() -> None:
    response = streamed([b"%PDF", b"-1.7"])
    chunks = GotenbergFileResult(response).chunks()
    _ = await anext(chunks)
    still_held = not is_let_go_of(response)

    _ = [chunk async for chunk in chunks]

    assert (still_held, is_let_go_of(response)) == (True, True)


async def test_the_answer_is_let_go_of_when_the_chunks_are_given_up_half_way() -> None:
    response = streamed([b"%PDF", b"-1.7"])

    async with aclosing(GotenbergFileResult(response).chunks()) as chunks:
        _ = await anext(chunks)

    assert is_let_go_of(response)


async def test_a_file_is_processed_once() -> None:
    result = GotenbergFileResult(streamed(), InMemoryProcessor())
    _ = await result.process()

    with pytest.raises(ProcessorError, match="once"):
        _ = await result.process()


async def test_a_file_processed_cannot_be_read_as_chunks() -> None:
    result = GotenbergFileResult(streamed(), InMemoryProcessor())
    _ = await result.process()

    with pytest.raises(ProcessorError, match="once"):
        _ = result.chunks()


async def test_a_file_being_read_as_chunks_cannot_be_processed() -> None:
    response = streamed([b"%PDF", b"-1.7"])
    result = GotenbergFileResult(response, InMemoryProcessor())
    chunks = result.chunks()
    first = await anext(chunks)

    with pytest.raises(ProcessorError, match="once"):
        _ = await result.process()

    # Being refused a second read takes nothing from the first: it goes on to the end.
    assert [first, *[chunk async for chunk in chunks]] == [b"%PDF", b"-1.7"]


async def test_the_chunks_are_handed_out_once() -> None:
    result = GotenbergFileResult(streamed())
    _ = result.chunks()

    with pytest.raises(ProcessorError, match="once"):
        _ = result.chunks()


async def test_a_file_closed_unread_cannot_be_processed() -> None:
    result = GotenbergFileResult(streamed(), InMemoryProcessor())
    await result.close()

    with pytest.raises(ProcessorError, match="closed"):
        _ = await result.process()


async def test_closing_leaves_chunks_handed_out_to_their_reader() -> None:
    response = streamed([b"%PDF", b"-1.7"])
    result = GotenbergFileResult(response)
    chunks = result.chunks()

    await result.close()

    assert [chunk async for chunk in chunks] == [b"%PDF", b"-1.7"]


async def test_a_file_processed_in_its_block_is_let_go_of_once() -> None:
    response = streamed([b"%PDF", b"-1.7"])

    async with GotenbergFileResult(response, InMemoryProcessor()) as result:
        made = await result.process()

    assert (made, response.get_info("canceled")) == (b"%PDF-1.7", False)


async def test_an_answer_that_is_not_a_file_is_refused_when_it_is_processed() -> None:
    response = streamed(b"", status=204)
    processor = _Recording()

    with pytest.raises(ClientError, match="HTTP 204"):
        _ = await GotenbergFileResult(response, processor).process()

    assert processor.files == []
    assert is_let_go_of(response)


async def test_an_answer_that_is_not_a_file_is_refused_when_its_chunks_are_read() -> None:
    response = streamed(b"", status=204)
    chunks = GotenbergFileResult(response).chunks()

    with pytest.raises(ClientError, match="HTTP 204"):
        _ = await anext(chunks)

    assert is_let_go_of(response)


def test_the_name_is_the_one_gotenberg_gave_the_file() -> None:
    assert GotenbergFileResult(streamed(headers=_NAMED)).get_file_name() == "report.pdf"


def test_a_name_that_is_not_all_ascii_is_read_in_full() -> None:
    result = GotenbergFileResult(
        streamed(
            headers={
                "Content-Disposition": (
                    "attachment; filename=\"r_sum_.pdf\"; filename*=UTF-8''r%C3%A9sum%C3%A9.pdf"
                )
            }
        )
    )

    assert result.get_file_name() == "résumé.pdf"


def test_a_file_gotenberg_gave_no_name_has_none() -> None:
    assert GotenbergFileResult(streamed()).get_file_name() is None


def test_the_content_type_is_the_one_gotenberg_answered_with() -> None:
    result = GotenbergFileResult(streamed(headers={"Content-Type": "text/plain; charset=utf-8"}))

    assert result.get_content_type() == "text/plain; charset=utf-8"


def test_an_answer_naming_no_content_type_has_none() -> None:
    assert GotenbergFileResult(streamed()).get_content_type() is None


def test_the_content_length_is_the_size_gotenberg_announced() -> None:
    assert GotenbergFileResult(streamed(b"%PDF-1.7")).get_content_length() == 8


def test_a_file_sent_without_its_size_has_no_content_length() -> None:
    assert GotenbergFileResult(streamed([b"%PDF", b"-1.7"])).get_content_length() is None


def test_a_content_length_that_is_no_number_is_none() -> None:
    result = GotenbergFileResult(streamed([b"%PDF"], {"Content-Length": "many"}))

    assert result.get_content_length() is None


def test_the_release_is_the_one_gotenberg_says_it_runs() -> None:
    result = GotenbergFileResult(streamed(headers={"Gotenberg-Version": "9.14.0"}))

    assert result.get_gotenberg_version() == Version.parse("9.14.0")


@pytest.mark.parametrize(
    "read",
    [
        GotenbergFileResult.get_file_name,
        GotenbergFileResult.get_content_type,
        GotenbergFileResult.get_content_length,
        GotenbergFileResult.get_status_code,
    ],
)
def test_nothing_is_read_off_an_answer_that_is_not_a_file(
    read: Callable[[GotenbergFileResult], object],
) -> None:
    result = GotenbergFileResult(streamed(b"", _NAMED, status=204))

    with pytest.raises(ClientError, match="HTTP 204"):
        _ = read(result)
