from __future__ import annotations

from abc import ABCMeta
from typing import TYPE_CHECKING, assert_type, cast, final, override

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.recording_client import RecordingClient
from tests.support.recording_logger import RecordingLogger
from tests.support.sample_builder import (
    EXTRA_HEADERS,
    WEBHOOK_EVENTS_URL,
    WEBHOOK_URL,
    SampleAccepted,
    SampleBuilder,
    SampleFile,
    sample_builder,
    to_webhook,
)
from xtr_gotenberg.builder import AbstractBuilder, BodyBag, HeadersBag, Payload
from xtr_gotenberg.builder._registry import registry_of
from xtr_gotenberg.enumeration import Disposition
from xtr_gotenberg.exception import (
    InvalidBuilderConfigurationError,
    MissingRequiredFieldError,
    VersionCompatibilityError,
)
from xtr_gotenberg.value_object import Cookie
from xtr_gotenberg.value_object.version import Version
from xtr_gotenberg.version import CheckedVersionFetcher, VersionFetcherInterface

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Callable

    from xtr_http_client_contracts import HttpResponseInterface

_OUTPUT_FILENAME = "Gotenberg-Output-Filename"
_TRACE = "Gotenberg-Trace"
_WEBHOOK = {
    WEBHOOK_URL: "https://hooks.example.com/file",
    WEBHOOK_EVENTS_URL: "https://hooks.example.com/events",
}


async def _made(builder: SampleBuilder, method: str) -> object:
    """Ask ``builder`` for its document as ``method`` does, naming a webhook where it needs one."""
    if method == "generate":
        return await builder.generate()
    return await to_webhook(builder).generate_async()


@final
class _CountingFetcher(VersionFetcherInterface):
    """Says which version it was given, and how many times it was asked."""

    def __init__(self, version: str = "9.14.0") -> None:
        self.asked = 0
        self._version = Version.parse(version)

    @override
    async def get(self) -> Version:
        self.asked += 1
        return self._version


@final
class _InMemory:
    """A processor, for the tests that hand one over; the builder never runs it."""

    async def process(
        self, file_name: str | None, chunks: AsyncIterator[bytes]
    ) -> tuple[str | None, bytes]:
        return file_name, b"".join([chunk async for chunk in chunks])


class _NoRoute(AbstractBuilder[SampleFile, SampleAccepted], metaclass=ABCMeta):
    @override
    def _file_result(self, response: HttpResponseInterface) -> SampleFile:
        return SampleFile(response, self._processor, self._disposition)

    @override
    def _async_result(self, response: HttpResponseInterface) -> SampleAccepted:
        return SampleAccepted(response)


@final
class _NeedsWidth(SampleBuilder):
    @override
    def _validate(self) -> None:
        if self.get_body_bag().get("paperWidth") is None:
            raise MissingRequiredFieldError("A paper width is needed")


@final
class _WidthSetLate(SampleBuilder):
    """Finishes at ``generate()`` what its setters could not do, then checks it."""

    @override
    async def _prepare(self) -> None:
        self.get_body_bag().set("paperWidth", "8.5in")

    @override
    def _validate(self) -> None:
        if self.get_body_bag().get("paperWidth") is None:
            raise MissingRequiredFieldError("A paper width is needed")


def test_a_builder_naming_no_route_cannot_be_made() -> None:
    make = cast("Callable[..., object]", _NoRoute)

    with pytest.raises(TypeError, match="_endpoint"):
        _ = make(RecordingClient(), CheckedVersionFetcher(_CountingFetcher()))


def test_it_starts_with_nothing_to_send() -> None:
    builder = sample_builder()

    assert builder.get_body_bag().all() == {}
    assert builder.get_headers_bag().all() == {}


def test_it_hands_back_the_same_bags_every_time() -> None:
    builder = sample_builder()

    assert builder.get_body_bag() is builder.get_body_bag()
    assert builder.get_headers_bag() is builder.get_headers_bag()


def test_its_bags_are_a_body_bag_and_a_headers_bag() -> None:
    builder = sample_builder()

    assert isinstance(builder.get_body_bag(), BodyBag)
    assert isinstance(builder.get_headers_bag(), HeadersBag)


def test_two_builders_share_no_bag() -> None:
    assert sample_builder().get_body_bag() is not sample_builder().get_body_bag()


def test_it_keeps_the_logger_its_behaviours_report_to() -> None:
    logger = RecordingLogger()
    version_fetcher = CheckedVersionFetcher(_CountingFetcher())

    assert SampleBuilder(RecordingClient(), version_fetcher, logger)._logger is logger


def test_it_reports_nowhere_unless_given_a_logger() -> None:
    assert sample_builder()._logger is None


def test_making_and_setting_up_a_builder_sends_and_asks_nothing() -> None:
    client = RecordingClient()
    fetcher = _CountingFetcher()

    builder = sample_builder(client, fetcher).landscape().file_name("report").trace("order-42")
    _ = builder.build_payload()

    assert (client.calls, fetcher.asked) == ([], 0)


def test_file_name_names_the_file_gotenberg_makes() -> None:
    builder = sample_builder().file_name("report")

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
    builder = sample_builder().file_name(given)

    assert builder.get_headers_bag().get(_OUTPUT_FILENAME) == sent


@pytest.mark.parametrize("name", ["report.final", "invoice.2026", "v1.2", ".pdf", "report."])
def test_file_name_keeps_a_dot_that_ends_no_such_extension(name: str) -> None:
    builder = sample_builder().file_name(name)

    assert builder.get_headers_bag().get(_OUTPUT_FILENAME) == name


@pytest.mark.parametrize("name", ["", "   "])
def test_file_name_refuses_a_name_holding_nothing(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="file name"):
        _ = sample_builder().file_name(name)


@pytest.mark.parametrize("name", ["a b(1)", "rapport ete", "100%_done", "C:colon", "x~y!z"])
def test_file_name_sends_any_ascii_name_as_it_is(name: str) -> None:
    builder = sample_builder().file_name(name)

    assert builder.get_headers_bag().get(_OUTPUT_FILENAME) == name


# Live, gotenberg/gotenberg:9.14.0 through HttpxHttpClient: a header value that is not ASCII
# never leaves — UnicodeEncodeError when the request is put together, whether the name is
# given as text or as its UTF-8 bytes read as latin-1. Gotenberg itself would take the raw
# UTF-8 bytes; percent-encoded or RFC 8187 text it keeps letter for letter.
@pytest.mark.parametrize("name", ["résumé", "rapport été.pdf", "日本語", "naïve — draft"])
def test_file_name_refuses_a_name_its_header_cannot_carry(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="ASCII"):
        _ = sample_builder().file_name(name)


@pytest.mark.parametrize("name", ["re\nport", "re\rport", "re\tport", "re\x00port", "re\x7fport"])
def test_file_name_refuses_a_control_character_its_header_cannot_carry(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="control character"):
        _ = sample_builder().file_name(name)


def test_file_name_says_which_control_characters_it_cannot_send() -> None:
    with pytest.raises(InvalidBuilderConfigurationError) as refused:
        _ = sample_builder().file_name("a\r\nb\r")

    assert r"'\r', '\n'" in str(refused.value)


@pytest.mark.parametrize("name", [" report", "report ", "report .pdf", " report.pdf"])
def test_file_name_refuses_a_name_its_header_would_send_with_blanks_around_it(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="space"):
        _ = sample_builder().file_name(name)


def test_file_name_says_which_characters_it_cannot_send() -> None:
    with pytest.raises(InvalidBuilderConfigurationError) as refused:
        _ = sample_builder().file_name("rapport été — brouillon")

    assert "'é', '—'" in str(refused.value)


def test_a_name_that_is_refused_leaves_the_builder_as_it_was() -> None:
    builder = sample_builder().file_name("report")

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = builder.file_name("résumé", Disposition.ATTACHMENT)

    assert builder.get_headers_bag().all() == {_OUTPUT_FILENAME: "report"}
    assert builder._disposition is Disposition.INLINE


@pytest.mark.anyio
async def test_a_file_is_shown_in_the_browser_unless_told_otherwise() -> None:
    result = await sample_builder().file_name("report").generate()

    assert result.disposition is Disposition.INLINE


@pytest.mark.anyio
async def test_file_name_says_whether_the_file_is_shown_or_saved() -> None:
    result = await sample_builder().file_name("report", Disposition.ATTACHMENT).generate()

    assert result.disposition is Disposition.ATTACHMENT


def test_trace_names_the_request_in_gotenberg_s_logs() -> None:
    builder = sample_builder().trace("order-42")

    assert builder.get_headers_bag().all() == {_TRACE: "order-42"}


@pytest.mark.anyio
async def test_no_processor_is_held_until_one_is_given() -> None:
    result = await sample_builder().generate()

    assert result.processor is None


@pytest.mark.anyio
async def test_the_processor_given_is_the_one_the_result_is_made_with() -> None:
    processor = _InMemory()

    result = await sample_builder().processor(processor).generate()

    assert result.processor is processor


def test_every_setter_hands_back_the_builder() -> None:
    builder = sample_builder()

    assert builder.file_name("report") is builder
    assert builder.trace("order-42") is builder
    assert builder.processor(_InMemory()) is builder


def test_the_payload_holds_the_fields_in_the_order_they_were_set() -> None:
    builder = sample_builder().paper_width("210mm").landscape()
    builder.get_body_bag().set("scale", 0.5)

    payload = builder.build_payload()

    assert list(payload.body.items()) == [
        ("paperWidth", "210mm"),
        ("landscape", "true"),
        ("scale", "0.5"),
    ]


def test_the_payload_holds_the_headers_in_the_order_they_were_set() -> None:
    builder = sample_builder().trace("order-42").file_name("report.pdf")

    assert list(builder.build_payload().headers.items()) == [
        (_TRACE, "order-42"),
        (_OUTPUT_FILENAME, "report"),
    ]


def test_a_field_is_written_by_the_normalizer_declared_for_it() -> None:
    cookie = Cookie("session", "s3cret", "example.com")

    payload = sample_builder().cookies([cookie]).build_payload()

    assert payload.body == {
        "cookies": '[{"name":"session","value":"s3cret","domain":"example.com",'
        '"secure":false,"httpOnly":false}]'
    }


def test_a_normalizer_may_write_several_parts() -> None:
    first, second = MultipartFile(b"%PDF-1", "a.pdf"), MultipartFile(b"%PDF-2", "b.pdf")

    payload = sample_builder().files(first, second).landscape().build_payload()

    assert payload.body == {"files": (first, second), "landscape": "true"}


def test_a_header_is_written_by_the_normalizer_declared_for_it() -> None:
    builder = sample_builder().webhook_extra_headers({"X-Job": "42", "Authorization": "Bearer t"})

    assert builder.build_payload().headers == {
        EXTRA_HEADERS: '{"Authorization":"Bearer t","X-Job":"42"}'
    }


def test_building_the_payload_twice_gives_the_same_payload() -> None:
    builder = sample_builder().landscape().trace("order-42")

    assert builder.build_payload() == builder.build_payload()


def test_what_the_class_declares_is_read_once_for_all_its_builders() -> None:
    first, second = sample_builder(), sample_builder()
    _ = first.build_payload()
    _ = second.build_payload()

    assert registry_of(type(first)) is registry_of(type(second))


def test_the_options_an_application_may_configure_are_listed_by_the_class() -> None:
    nodes = SampleBuilder.configuration_nodes()

    assert sorted(nodes) == ["cookies", "files", "landscape", "paper_width"]
    assert nodes["landscape"].value_type is bool


@pytest.mark.anyio
async def test_generate_sends_the_payload_to_the_builder_s_route() -> None:
    client = RecordingClient()

    _ = await sample_builder(client).landscape().trace("order-42").generate()

    assert client.calls == [("forms/sample", Payload({"landscape": "true"}, {_TRACE: "order-42"}))]


@pytest.mark.anyio
async def test_generate_hands_back_what_the_builder_makes_of_the_answer() -> None:
    client = RecordingClient()

    result = await sample_builder(client).generate()

    _ = assert_type(result, SampleFile)
    assert result == SampleFile(client.response, None, Disposition.INLINE)


@pytest.mark.anyio
async def test_generate_async_sends_the_same_request() -> None:
    client = RecordingClient()

    _ = await to_webhook(sample_builder(client).landscape()).generate_async()

    assert client.calls == [("forms/sample", Payload({"landscape": "true"}, _WEBHOOK))]


@pytest.mark.anyio
async def test_generate_async_hands_back_what_the_builder_makes_of_the_acceptance() -> None:
    client = RecordingClient()

    result = await to_webhook(sample_builder(client)).generate_async()

    _ = assert_type(result, SampleAccepted)
    assert result == SampleAccepted(client.response)


@pytest.mark.anyio
@pytest.mark.parametrize("named", [_WEBHOOK, {WEBHOOK_URL: "https://hooks.example.com/file"}])
async def test_generate_refuses_a_builder_naming_a_webhook_before_anything_is_sent(
    named: dict[str, str],
) -> None:
    client = RecordingClient()
    fetcher = _CountingFetcher()
    builder = sample_builder(client, fetcher)
    for name, url in named.items():
        builder.get_headers_bag().set(name, url)

    with pytest.raises(InvalidBuilderConfigurationError, match=r"generate_async\(\)"):
        _ = await builder.generate()

    assert (client.calls, fetcher.asked) == ([], 0)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "named", [{}, {WEBHOOK_URL: "https://hooks.example.com/file"}, {WEBHOOK_EVENTS_URL: "x"}]
)
async def test_generate_async_refuses_a_builder_naming_no_whole_webhook_before_anything_is_sent(
    named: dict[str, str],
) -> None:
    client = RecordingClient()
    fetcher = _CountingFetcher()
    builder = sample_builder(client, fetcher)
    for name, url in named.items():
        builder.get_headers_bag().set(name, url)

    with pytest.raises(InvalidBuilderConfigurationError, match="webhook"):
        _ = await builder.generate_async()

    assert (client.calls, fetcher.asked) == ([], 0)


@pytest.mark.anyio
async def test_the_way_a_document_is_asked_for_is_checked_before_it_is_prepared() -> None:
    builder = _WidthSetLate(RecordingClient(), CheckedVersionFetcher(_CountingFetcher()))

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = await builder.generate_async()

    assert builder.get_body_bag().all() == {}


@pytest.mark.anyio
async def test_a_builder_can_generate_again() -> None:
    client = RecordingClient()
    builder = sample_builder(client).landscape()

    _ = await builder.generate()
    _ = await builder.landscape(landscape=False).generate()

    assert [payload.body for _, payload in client.calls] == [
        {"landscape": "true"},
        {"landscape": "false"},
    ]


@pytest.mark.anyio
@pytest.mark.parametrize("method", ["generate", "generate_async"])
async def test_a_builder_missing_what_its_route_needs_sends_and_asks_nothing(method: str) -> None:
    client = RecordingClient()
    fetcher = _CountingFetcher()
    builder = _NeedsWidth(client, CheckedVersionFetcher(fetcher))

    with pytest.raises(MissingRequiredFieldError, match="paper width"):
        _ = await _made(builder, method)

    assert (client.calls, fetcher.asked) == ([], 0)


@pytest.mark.anyio
async def test_what_is_finished_at_generate_is_there_to_be_checked_and_sent() -> None:
    client = RecordingClient()
    builder = _WidthSetLate(client, CheckedVersionFetcher(_CountingFetcher()))

    _ = await builder.generate()

    assert [payload.body for _, payload in client.calls] == [{"paperWidth": "8.5in"}]


@pytest.mark.anyio
async def test_the_version_is_asked_for_when_a_document_is_made() -> None:
    fetcher = _CountingFetcher()

    _ = await sample_builder(version_fetcher=fetcher).generate()

    assert fetcher.asked == 1


@pytest.mark.anyio
@pytest.mark.parametrize("method", ["generate", "generate_async"])
async def test_a_server_older_than_gotenberg_9_is_refused_before_anything_is_sent(
    method: str,
) -> None:
    client = RecordingClient()
    builder = sample_builder(client, _CountingFetcher("8.40.0"))

    with pytest.raises(VersionCompatibilityError, match=r"8\.40\.0"):
        _ = await _made(builder, method)

    assert client.calls == []


@pytest.mark.anyio
async def test_a_dated_server_is_reported_once_however_many_documents_are_made() -> None:
    client = RecordingClient()
    logger = RecordingLogger()
    version_fetcher = CheckedVersionFetcher(_CountingFetcher("9.13.0"), logger)

    _ = await SampleBuilder(client, version_fetcher).generate()
    _ = await SampleBuilder(client, version_fetcher).generate()
    _ = await to_webhook(SampleBuilder(client, version_fetcher)).generate_async()

    assert (len(logger.records), len(client.calls)) == (1, 3)
