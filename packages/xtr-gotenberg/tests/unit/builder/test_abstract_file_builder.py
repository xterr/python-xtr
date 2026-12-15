from __future__ import annotations

from abc import ABCMeta
from typing import TYPE_CHECKING, assert_type, cast, final, override

import pytest
from xtr_http_kernel.bridge import StarletteHttpFactory

from tests.support.recording_client import RecordingClient
from tests.support.sample_builder import PaperBehavior, to_webhook
from tests.support.streamed_response import is_let_go_of, streamed
from xtr_gotenberg.builder import AbstractBuilder
from xtr_gotenberg.builder.abstract_file_builder import AbstractFileBuilder
from xtr_gotenberg.enumeration import Disposition
from xtr_gotenberg.exception import ClientError, InvalidBuilderConfigurationError
from xtr_gotenberg.processor import InMemoryProcessor
from xtr_gotenberg.result import GotenbergAsyncResult, GotenbergFileResult
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

if TYPE_CHECKING:
    from collections.abc import Callable

pytestmark = pytest.mark.anyio

_NAMED = {"Content-Disposition": 'attachment; filename="report.pdf"'}
_OUTPUT_FILENAME = "Gotenberg-Output-Filename"
_TRACE = "Gotenberg-Trace"


class _NoRoute(AbstractFileBuilder, metaclass=ABCMeta):
    """A builder left abstract: it names no route."""


@final
class _Merge(PaperBehavior, AbstractFileBuilder):
    """A builder of one route, with a behaviour mixed in as every real one has."""

    @property
    @override
    def _endpoint(self) -> str:
        return "forms/pdf/merge"


def _builder(client: RecordingClient | None = None) -> _Merge:
    return _Merge(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
    )


@pytest.fixture
def client() -> RecordingClient:
    answering = RecordingClient()
    answering.response = streamed([b"%PDF", b"-1.7"], _NAMED)
    return answering


def test_it_is_a_builder(client: RecordingClient) -> None:
    assert isinstance(_builder(client), AbstractBuilder)


def test_a_builder_naming_no_route_cannot_be_made(client: RecordingClient) -> None:
    make = cast("Callable[..., object]", _NoRoute)

    with pytest.raises(TypeError, match="_endpoint"):
        _ = make(client, CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)))


async def test_generating_hands_back_the_file_gotenberg_answered_with(
    client: RecordingClient,
) -> None:
    result = await _builder(client).landscape().generate()

    _ = assert_type(result, GotenbergFileResult)
    assert [chunk async for chunk in result.chunks()] == [b"%PDF", b"-1.7"]
    assert [endpoint for endpoint, _ in client.calls] == ["forms/pdf/merge"]


async def test_the_file_is_processed_by_the_processor_the_builder_was_given(
    client: RecordingClient,
) -> None:
    result = await _builder(client).processor(InMemoryProcessor()).generate()

    assert await result.process() == b"%PDF-1.7"


async def test_without_a_processor_the_file_is_read_and_nothing_is_made_of_it(
    client: RecordingClient,
) -> None:
    result = await _builder(client).generate()

    assert await result.process() is None


def test_file_name_names_the_file_gotenberg_makes() -> None:
    builder = _builder().file_name("report")

    assert builder.get_headers_bag().all() == {_OUTPUT_FILENAME: "report"}


@pytest.mark.parametrize(
    ("given", "sent"),
    [
        ("report.pdf", "report"),
        ("shot.PNG", "shot"),
        ("page.jpeg", "page"),
        ("page.jpg", "page"),
        ("page.webp", "page"),
        ("bundle.zip", "bundle"),
        ("text.txt", "text"),
        ("text.md", "text"),
        ("report.pdf.pdf", "report.pdf"),
    ],
)
def test_file_name_drops_one_extension_gotenberg_would_write_again(given: str, sent: str) -> None:
    builder = _builder().file_name(given)

    assert builder.get_headers_bag().get(_OUTPUT_FILENAME) == sent


@pytest.mark.parametrize("name", ["report.final", "invoice.2026", "v1.2", ".pdf", "report."])
def test_file_name_keeps_a_dot_that_ends_no_such_extension(name: str) -> None:
    builder = _builder().file_name(name)

    assert builder.get_headers_bag().get(_OUTPUT_FILENAME) == name


@pytest.mark.parametrize("name", ["", "   "])
def test_file_name_refuses_a_name_holding_nothing(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="file name"):
        _ = _builder().file_name(name)


@pytest.mark.parametrize("name", ["a b(1)", "rapport ete", "100%_done", "C:colon", "x~y!z"])
def test_file_name_sends_any_ascii_name_as_it_is(name: str) -> None:
    builder = _builder().file_name(name)

    assert builder.get_headers_bag().get(_OUTPUT_FILENAME) == name


# Live, gotenberg/gotenberg:9.14.0 through HttpxHttpClient: a header value that is not ASCII
# never leaves — UnicodeEncodeError when the request is put together, whether the name is
# given as text or as its UTF-8 bytes read as latin-1. Gotenberg itself would take the raw
# UTF-8 bytes; percent-encoded or RFC 8187 text it keeps letter for letter.
@pytest.mark.parametrize("name", ["résumé", "rapport été.pdf", "日本語", "naïve — draft"])
def test_file_name_refuses_a_name_its_header_cannot_carry(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="ASCII"):
        _ = _builder().file_name(name)


@pytest.mark.parametrize("name", ["re\nport", "re\rport", "re\tport", "re\x00port", "re\x7fport"])
def test_file_name_refuses_a_control_character_its_header_cannot_carry(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="control character"):
        _ = _builder().file_name(name)


def test_file_name_says_which_control_characters_it_cannot_send() -> None:
    with pytest.raises(InvalidBuilderConfigurationError) as refused:
        _ = _builder().file_name("a\r\nb\r")

    assert r"'\r', '\n'" in str(refused.value)


@pytest.mark.parametrize("name", [" report", "report ", "report .pdf", " report.pdf"])
def test_file_name_refuses_a_name_its_header_would_send_with_blanks_around_it(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="space"):
        _ = _builder().file_name(name)


def test_file_name_says_which_characters_it_cannot_send() -> None:
    with pytest.raises(InvalidBuilderConfigurationError) as refused:
        _ = _builder().file_name("rapport été — brouillon")

    assert "'é', '—'" in str(refused.value)


def test_a_name_that_is_refused_leaves_the_builder_as_it_was() -> None:
    builder = _builder().file_name("report")

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = builder.file_name("résumé", Disposition.ATTACHMENT)

    assert builder.get_headers_bag().all() == {_OUTPUT_FILENAME: "report"}
    assert builder._disposition is Disposition.INLINE


def test_the_file_name_is_sent_after_the_headers_set_before_it() -> None:
    builder = _builder().trace("order-42").file_name("report.pdf")

    assert list(builder.build_payload().headers.items()) == [
        (_TRACE, "order-42"),
        (_OUTPUT_FILENAME, "report"),
    ]


def test_naming_the_file_and_giving_a_processor_hand_back_the_builder() -> None:
    builder = _builder()

    assert builder.file_name("report") is builder
    assert builder.processor(InMemoryProcessor()) is builder


def test_naming_the_file_and_giving_a_processor_send_and_ask_nothing() -> None:
    client = RecordingClient()

    _ = _builder(client).file_name("report").processor(InMemoryProcessor()).build_payload()

    assert client.calls == []


async def test_a_file_is_shown_in_the_browser_unless_told_otherwise(
    client: RecordingClient,
) -> None:
    result = await _builder(client).file_name("report").generate()

    sendable = await result.to_response(StarletteHttpFactory())

    assert sendable.headers["content-disposition"] == 'inline; filename="report.pdf"'


async def test_the_file_is_passed_on_as_the_builder_said_a_browser_receives_it(
    client: RecordingClient,
) -> None:
    result = await _builder(client).file_name("report", Disposition.ATTACHMENT).generate()

    sendable = await result.to_response(StarletteHttpFactory())

    assert sendable.headers["content-disposition"] == 'attachment; filename="report.pdf"'


async def test_generating_for_a_webhook_hands_back_gotenbergs_acknowledgement(
    client: RecordingClient,
) -> None:
    client.response = streamed(b"", status=204)

    result = await to_webhook(_builder(client)).generate_async()

    _ = assert_type(result, GotenbergAsyncResult)
    assert result.get_status_code() == 204


async def test_an_acknowledgement_does_not_hold_the_connection_it_came_through(
    client: RecordingClient,
) -> None:
    acknowledgement = streamed(b"", status=204)
    client.response = acknowledgement

    _ = await to_webhook(_builder(client)).generate_async()

    assert is_let_go_of(acknowledgement)


async def test_a_file_answered_where_a_webhook_was_to_get_it_is_refused_and_let_go_of(
    client: RecordingClient,
) -> None:
    file = streamed([b"%PDF", b"-1.7"], _NAMED)
    client.response = file

    with pytest.raises(ClientError, match=r"generate\(\)"):
        _ = await to_webhook(_builder(client)).generate_async()

    assert is_let_go_of(file)
