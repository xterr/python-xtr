"""A generated file answered through the web framework, as a controller would."""

from __future__ import annotations

import asyncio
import gc
from typing import TYPE_CHECKING, cast

import pytest
from starlette.requests import ClientDisconnect
from starlette.responses import StreamingResponse
from xtr_http_kernel.bridge import StarletteHttpFactory
from xtr_http_message_contracts import StreamInterface

from tests.support.stalled_body import StalledBody
from tests.support.streamed_response import is_let_go_of, streamed
from xtr_gotenberg.enumeration import Disposition
from xtr_gotenberg.exception import ClientError, ProcessorError
from xtr_gotenberg.processor import InMemoryProcessor
from xtr_gotenberg.result import GotenbergFileResult

if TYPE_CHECKING:
    from starlette.responses import Response
    from starlette.types import Message

pytestmark = pytest.mark.anyio

_NAMED = {"Content-Disposition": 'attachment; filename="report.pdf"'}
_FILE = [b"%PDF", b"-1.7", b"\n"]


@pytest.fixture
def factory() -> StarletteHttpFactory:
    return StarletteHttpFactory()


async def _no_message() -> Message:
    """A client that stays and says nothing more."""
    _ = await asyncio.Event().wait()
    return {"type": "http.disconnect"}


async def _sent(response: Response) -> list[Message]:
    """Every message ``response`` hands a server while a client reads all of it."""
    messages: list[Message] = []

    async def send(message: Message) -> None:
        messages.append(message)

    await response({"type": "http"}, _no_message, send)

    return messages


def _body_of(messages: list[Message]) -> bytes:
    return b"".join(
        cast("bytes", message["body"])
        for message in messages
        if message["type"] == "http.response.body"
    )


def test_the_stalled_body_is_a_stream() -> None:
    assert isinstance(StalledBody(), StreamInterface)


async def test_the_stalled_body_hands_over_its_pieces_then_waits() -> None:
    body = StalledBody(b"%PDF", b"-1.7")
    pieces = [await body.read(64), await body.read(64)]
    waiting = asyncio.ensure_future(body.read(64))

    _ = await body.stalled.wait()

    assert (pieces, waiting.done(), body.closed) == ([b"%PDF", b"-1.7"], False, False)
    _ = waiting.cancel()


async def test_the_file_goes_out_whole(factory: StarletteHttpFactory) -> None:
    result = GotenbergFileResult(streamed(_FILE, _NAMED))

    messages = await _sent(await result.to_response(factory))

    assert cast("int", messages[0]["status"]) == 200
    assert _body_of(messages) == b"%PDF-1.7\n"


async def test_the_file_goes_out_a_chunk_at_a_time(factory: StarletteHttpFactory) -> None:
    result = GotenbergFileResult(streamed(b"%PDF-1.7", _NAMED))

    sendable = await result.to_response(factory)

    assert isinstance(sendable, StreamingResponse)


async def test_a_file_gotenberg_announced_no_length_of_goes_out_without_one(
    factory: StarletteHttpFactory,
) -> None:
    # A body given as pieces announces no length, as a route streaming what it found does.
    sendable = await GotenbergFileResult(streamed(_FILE, _NAMED)).to_response(factory)

    assert "content-length" not in sendable.headers


async def test_what_gotenberg_says_of_the_file_is_passed_on(factory: StarletteHttpFactory) -> None:
    result = GotenbergFileResult(
        streamed(
            headers={
                **_NAMED,
                "Content-Type": "application/pdf",
                "Gotenberg-Trace": "order-42",
                "Gotenberg-Version": "9.14.0",
            }
        )
    )

    sendable = await result.to_response(factory)

    assert (
        sendable.headers["content-type"],
        sendable.headers["gotenberg-trace"],
        sendable.headers["gotenberg-version"],
    ) == ("application/pdf", "order-42", "9.14.0")


async def test_what_tells_a_browser_nothing_of_the_file_is_left_behind(
    factory: StarletteHttpFactory,
) -> None:
    result = GotenbergFileResult(
        streamed(
            _FILE,
            headers={
                **_NAMED,
                "Accept-Ranges": "bytes",
                "Last-Modified": "Tue, 15 Dec 2026 23:44:34 GMT",
                "Traceparent": "00-9ea68ddb158c2f49f3f048c45d3bde98-401a5c587e2ba0c2-01",
                "X-Something-New": "1",
            },
        )
    )

    sendable = await result.to_response(factory)

    # No range is served and nothing is revalidated here, and Gotenberg's trace is its own.
    assert sorted(sendable.headers) == ["content-disposition", "x-accel-buffering"]


async def test_the_length_gotenberg_announced_is_passed_on(
    factory: StarletteHttpFactory,
) -> None:
    result = GotenbergFileResult(streamed(_FILE, {**_NAMED, "Content-Length": "9"}))

    messages = await _sent(await result.to_response(factory))

    assert (b"content-length", b"9") in cast("list[tuple[bytes, bytes]]", messages[0]["headers"])
    assert _body_of(messages) == b"%PDF-1.7\n"


async def test_the_length_of_a_body_sent_encoded_is_left_behind(
    factory: StarletteHttpFactory,
) -> None:
    # The HTTP client hands the body over decoded: its length is not what Gotenberg announced.
    headers = {**_NAMED, "Content-Encoding": "gzip", "Content-Length": "4"}

    sendable = await GotenbergFileResult(streamed(_FILE, headers)).to_response(factory)

    assert "content-length" not in sendable.headers


async def test_what_only_held_between_gotenberg_and_here_is_left_behind(
    factory: StarletteHttpFactory,
) -> None:
    result = GotenbergFileResult(
        streamed(
            headers={
                **_NAMED,
                "Connection": "keep-alive, X-Per-Hop",
                "Keep-Alive": "timeout=5",
                "Proxy-Authenticate": "Basic",
                "Proxy-Connection": "keep-alive",
                "TE": "trailers",
                "Trailer": "Expires",
                "Transfer-Encoding": "chunked",
                "Upgrade": "h2c",
                "X-Per-Hop": "1",
                "Content-Encoding": "gzip",
                "Content-Type": "application/pdf",
            }
        )
    )

    sendable = await result.to_response(factory)

    assert sorted(sendable.headers) == ["content-disposition", "content-type", "x-accel-buffering"]


async def test_what_the_server_answering_says_of_itself_is_left_for_it_to_say(
    factory: StarletteHttpFactory,
) -> None:
    result = GotenbergFileResult(
        streamed(
            _FILE,
            headers={
                **_NAMED,
                "Date": "Tue, 15 Dec 2026 12:30:13 GMT",
                "Server": "a proxy in front of Gotenberg",
            },
        )
    )

    sendable = await result.to_response(factory)

    # The server sending the response stamps both itself: passed on, each would go out twice.
    assert sorted(sendable.headers) == ["content-disposition", "x-accel-buffering"]


async def test_a_proxy_in_front_is_told_not_to_hold_the_file_back(
    factory: StarletteHttpFactory,
) -> None:
    sendable = await GotenbergFileResult(streamed(headers=_NAMED)).to_response(factory)

    assert sendable.headers["x-accel-buffering"] == "no"


@pytest.mark.parametrize(
    ("disposition", "header"),
    [
        (Disposition.INLINE, 'inline; filename="report.pdf"'),
        (Disposition.ATTACHMENT, 'attachment; filename="report.pdf"'),
    ],
)
async def test_the_file_is_shown_or_saved_as_the_builder_asked(
    factory: StarletteHttpFactory, disposition: Disposition, header: str
) -> None:
    result = GotenbergFileResult(streamed(headers=_NAMED), None, disposition)

    sendable = await result.to_response(factory)

    assert sendable.headers.getlist("content-disposition") == [header]


async def test_a_file_is_shown_unless_the_builder_asked_otherwise(
    factory: StarletteHttpFactory,
) -> None:
    sendable = await GotenbergFileResult(streamed(headers=_NAMED)).to_response(factory)

    assert sendable.headers["content-disposition"] == 'inline; filename="report.pdf"'


async def test_a_name_that_is_not_all_ascii_is_passed_on_in_full(
    factory: StarletteHttpFactory,
) -> None:
    named = "attachment; filename=\"r_sum_.pdf\"; filename*=UTF-8''r%C3%A9sum%C3%A9.pdf"
    result = GotenbergFileResult(streamed(headers={"Content-Disposition": named}))

    sendable = await result.to_response(factory)

    assert sendable.headers["content-disposition"] == (
        "inline; filename=\"r_sum_.pdf\"; filename*=UTF-8''r%C3%A9sum%C3%A9.pdf"
    )


async def test_a_file_gotenberg_gave_no_name_is_passed_on_without_one(
    factory: StarletteHttpFactory,
) -> None:
    sendable = await GotenbergFileResult(streamed()).to_response(factory)

    assert sendable.headers["content-disposition"] == "inline"


async def test_a_result_closed_once_passed_on_leaves_the_answer_to_the_response(
    factory: StarletteHttpFactory,
) -> None:
    async with GotenbergFileResult(streamed(_FILE, _NAMED)) as result:
        sendable = await result.to_response(factory)

    assert _body_of(await _sent(sendable)) == b"%PDF-1.7\n"


async def test_the_answer_is_let_go_of_once_the_file_went_out(
    factory: StarletteHttpFactory,
) -> None:
    response = streamed(_FILE, _NAMED)
    sendable = await GotenbergFileResult(response).to_response(factory)
    still_held = not is_let_go_of(response)

    _ = await _sent(sendable)

    assert (still_held, is_let_go_of(response)) == (True, True)


async def test_a_client_gone_while_the_rest_of_the_file_is_awaited_lets_go_of_the_answer(
    factory: StarletteHttpFactory,
) -> None:
    body = StalledBody(b"%PDF")
    result = GotenbergFileResult(streamed(headers=_NAMED).with_body(body))
    sendable = await result.to_response(factory)
    messages: list[Message] = []

    async def send(message: Message) -> None:
        messages.append(message)

    async def gone_once_the_file_stalls() -> Message:
        _ = await body.stalled.wait()
        return {"type": "http.disconnect"}

    await sendable({"type": "http"}, gone_once_the_file_stalls, send)

    assert _body_of(messages) == b"%PDF"
    assert body.closed


async def test_a_client_found_gone_when_a_chunk_is_sent_lets_go_of_the_answer(
    factory: StarletteHttpFactory,
) -> None:
    response = streamed(_FILE, _NAMED)
    sendable = await GotenbergFileResult(response).to_response(factory)

    async def send(message: Message) -> None:
        if message["type"] == "http.response.body":
            raise BrokenPipeError

    with pytest.raises(ClientDisconnect):
        await sendable({"type": "http", "asgi": {"spec_version": "2.4"}}, _no_message, send)

    # Nothing asks for the next chunk any more: the response is dropped where it stood, and
    # what it was reading from is let go of as the event loop collects it.
    del sendable
    _ = gc.collect()
    for _ in range(10):
        await asyncio.sleep(0)
    assert is_let_go_of(response)


async def test_a_file_answered_with_cannot_be_processed_as_well(
    factory: StarletteHttpFactory,
) -> None:
    result = GotenbergFileResult(streamed(_FILE, _NAMED), InMemoryProcessor())
    sendable = await result.to_response(factory)

    with pytest.raises(ProcessorError, match="once"):
        _ = await result.process()

    assert _body_of(await _sent(sendable)) == b"%PDF-1.7\n"


async def test_a_file_processed_cannot_be_answered_with(factory: StarletteHttpFactory) -> None:
    result = GotenbergFileResult(streamed(_FILE, _NAMED), InMemoryProcessor())
    _ = await result.process()

    with pytest.raises(ProcessorError, match="once"):
        _ = await result.to_response(factory)


async def test_an_answer_that_is_not_a_file_is_not_passed_on(
    factory: StarletteHttpFactory,
) -> None:
    response = streamed(b"", status=204)

    with pytest.raises(ClientError, match="HTTP 204"):
        _ = await GotenbergFileResult(response).to_response(factory)

    assert is_let_go_of(response)
