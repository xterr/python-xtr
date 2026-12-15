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
from xtr_gotenberg.exception import ClientError
from xtr_gotenberg.processor import InMemoryProcessor
from xtr_gotenberg.result import GotenbergAsyncResult, GotenbergFileResult
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

if TYPE_CHECKING:
    from collections.abc import Callable

pytestmark = pytest.mark.anyio

_NAMED = {"Content-Disposition": 'attachment; filename="report.pdf"'}


class _NoRoute(AbstractFileBuilder, metaclass=ABCMeta):
    """A builder left abstract: it names no route."""


@final
class _Merge(PaperBehavior, AbstractFileBuilder):
    """A builder of one route, with a behaviour mixed in as every real one has."""

    @property
    @override
    def _endpoint(self) -> str:
        return "forms/pdf/merge"


def _builder(client: RecordingClient) -> _Merge:
    return _Merge(client, CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)))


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
