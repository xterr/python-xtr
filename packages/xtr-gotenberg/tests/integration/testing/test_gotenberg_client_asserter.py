"""The asserter against the client it stands in for: the same contract, the same parts.

Each contract test runs once against the asserter and once against :class:`GotenbergClient`
— over a real HTTP client and a real server where what is checked happens on the way out,
over a scripted one answering as Gotenberg 9.14 does where it is the server's answer. The
fidelity test sends one builder through both and compares the parts the asserter recorded
with those the fixture server's ``/multipart`` echo found on the wire.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_http_client import HttpxHttpClient, MockHttpClient, MockResponse
from xtr_http_client_contracts import InvalidArgumentError, MultipartFile, TransportError
from xtr_http_client_contracts.testing import TestHttpServer

from xtr_gotenberg.builder import Payload
from xtr_gotenberg.builder.pdf.merge_pdf_builder import MergePdfBuilder
from xtr_gotenberg.client import GotenbergClient, GotenbergClientInterface
from xtr_gotenberg.enumeration import FileBookmarkLabel
from xtr_gotenberg.testing import GotenbergClientAsserter, RecordedPart
from xtr_gotenberg.value_object import FileBookmarks
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator, Mapping
    from pathlib import Path

    from xtr_http_client_contracts import RequestOptions

pytestmark = pytest.mark.anyio

# The fixture server's echo of how a body was framed and of every part it held.
_ECHO: Final = "multipart"
# What Gotenberg 9.14.0 answers its two system routes with, as the pinned server did.
_VERSION: Final = b"9.14.0"
_HEALTH: Final = (
    b'{"status":"up","details":{"chromium":{"status":"up","timestamp":"t"},'
    b'"libreoffice":{"status":"up","timestamp":"t"}}}'
)


@pytest.fixture(scope="module")
def server() -> Iterator[TestHttpServer]:
    with TestHttpServer() as running:
        yield running


@pytest.fixture
async def http_client(server: TestHttpServer) -> AsyncIterator[HttpxHttpClient]:
    async with HttpxHttpClient({"base_uri": server.base_uri}) as opened:
        yield opened


@pytest.fixture(params=["asserter", "client"])
def over_the_wire(
    request: pytest.FixtureRequest, http_client: HttpxHttpClient
) -> GotenbergClientInterface:
    """The asserter, or the client it stands in for sending to the fixture server."""
    if cast("str", request.param) == "asserter":
        return GotenbergClientAsserter()
    return GotenbergClient(http_client)


def _as_gotenberg(method: str, url: str, options: RequestOptions) -> MockResponse:
    """Answer the system routes as the pinned Gotenberg server answered them."""
    del method, options
    if url.endswith("/version"):
        return MockResponse(_VERSION, {"response_headers": {"Content-Type": "text/plain"}})
    return MockResponse(_HEALTH, {"response_headers": {"Content-Type": "application/json"}})


@pytest.fixture(params=["asserter", "client"])
def as_gotenberg(request: pytest.FixtureRequest) -> GotenbergClientInterface:
    """The asserter, or the client it stands in for answered as Gotenberg answers."""
    if cast("str", request.param) == "asserter":
        return GotenbergClientAsserter()
    return GotenbergClient(MockHttpClient(_as_gotenberg, base_uri="http://gotenberg.test/"))


async def test_both_refuse_a_path_naming_no_file_before_sending_it(
    over_the_wire: GotenbergClientInterface, tmp_path: Path
) -> None:
    payload = Payload({"files": (MultipartFile(tmp_path / "missing.pdf", "missing.pdf"),)}, {})

    with pytest.raises(InvalidArgumentError, match=r"missing\.pdf"):
        _ = await over_the_wire.call(_ECHO, payload)


async def test_both_answer_with_a_body_read_once(over_the_wire: GotenbergClientInterface) -> None:
    async with await over_the_wire.call(_ECHO, Payload({"url": "https://a.test"}, {})) as answer:
        _ = await answer.get_content()

        with pytest.raises(TransportError):
            _ = await answer.get_content()


async def test_both_report_the_server_up(as_gotenberg: GotenbergClientInterface) -> None:
    assert (await as_gotenberg.health()).up


async def test_both_report_the_pinned_release(as_gotenberg: GotenbergClientInterface) -> None:
    assert await as_gotenberg.version() == version_policy.PINNED


def _merge(client: GotenbergClientInterface, document: Path) -> MergePdfBuilder:
    """A builder sending text, JSON holding more than ASCII, files of each kind, and headers."""
    return (
        MergePdfBuilder(
            client,
            CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
            WebhookConfigurationRegistry({}),
        )
        .files(MultipartFile(b"%PDF-a\x00\xff", "a.pdf", "application/x-pdf"), document)
        .sort_files_by_call()
        .file_bookmarks(
            FileBookmarks(label=(FileBookmarkLabel.FILENAME,), labels={"b.pdf": "Annexe été"})
        )
        .drop_signatures()
        .file_name("merged")
        .trace("job-1")
    )


def _on_the_wire(echoed: Mapping[str, object]) -> RecordedPart:
    """A part as the echo found it, its content back to the bytes that were sent."""
    sent = str(echoed["content"]).encode("latin-1")
    file_name = cast("str | None", echoed["filename"])
    return RecordedPart(
        str(echoed["name"]),
        file_name,
        cast("str | None", echoed["content-type"]),
        sent if file_name is not None else sent.decode(),
    )


async def test_a_builder_is_recorded_as_the_parts_the_wire_carries(
    http_client: HttpxHttpClient, tmp_path: Path
) -> None:
    document = tmp_path / "b.pdf"
    _ = document.write_bytes(b"%PDF-b\r\n--not-a-boundary\r\n")
    asserter = GotenbergClientAsserter()
    builder = _merge(asserter, document)

    _ = await builder.generate()
    async with await GotenbergClient(http_client).call(_ECHO, builder.build_payload()) as answer:
        echo = await answer.to_array()

    wire = [_on_the_wire(part) for part in cast("list[Mapping[str, object]]", echo["parts"])]
    assert list(asserter.get_calls()[0].parts) == wire
