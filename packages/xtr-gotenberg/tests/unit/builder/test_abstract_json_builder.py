from __future__ import annotations

from abc import ABCMeta
from typing import TYPE_CHECKING, assert_type, cast, final, override

import pytest

from tests.support.recording_client import RecordingClient
from tests.support.sample_builder import WEBHOOK_EVENTS_URL, WEBHOOK_URL
from tests.support.streamed_response import is_let_go_of, streamed
from xtr_gotenberg.builder import AbstractBuilder, AbstractJsonBuilder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.result import GotenbergJsonResult
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

if TYPE_CHECKING:
    from collections.abc import Callable

pytestmark = pytest.mark.anyio

_FOUND = b'{"a.pdf": {"pages": 3}, "b.pdf": {"pages": 1}}'


class _NoRoute(AbstractJsonBuilder, metaclass=ABCMeta):
    """A builder left abstract: it names no route."""


@final
class _Info(AbstractJsonBuilder):
    """A builder of one read route."""

    @property
    @override
    def _endpoint(self) -> str:
        return "forms/pdf/info"


def _builder(client: RecordingClient) -> _Info:
    return _Info(client, CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)))


@pytest.fixture
def client() -> RecordingClient:
    answering = RecordingClient()
    answering.response = streamed([_FOUND[:9], _FOUND[9:]], {"Content-Type": "application/json"})
    return answering


def test_it_is_a_builder(client: RecordingClient) -> None:
    assert isinstance(_builder(client), AbstractBuilder)


def test_a_builder_naming_no_route_cannot_be_made(client: RecordingClient) -> None:
    make = cast("Callable[..., object]", _NoRoute)

    with pytest.raises(TypeError, match="_endpoint"):
        _ = make(client, CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)))


async def test_generating_hands_back_what_gotenberg_found_by_the_name_of_each_file(
    client: RecordingClient,
) -> None:
    result = await _builder(client).generate()

    _ = assert_type(result, GotenbergJsonResult)
    assert await result.json() == {"a.pdf": {"pages": 3}, "b.pdf": {"pages": 1}}
    assert [endpoint for endpoint, _ in client.calls] == ["forms/pdf/info"]


async def test_the_answer_is_let_go_of_once_what_was_found_is_read(
    client: RecordingClient,
) -> None:
    answer = streamed(_FOUND, {"Content-Type": "application/json"})
    client.response = answer

    _ = await (await _builder(client).generate()).json()

    assert is_let_go_of(answer)


async def test_asking_for_the_answer_at_a_webhook_is_refused_before_anything_is_sent(
    client: RecordingClient,
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"generate\(\)"):
        _ = await _builder(client).generate_async()

    assert client.calls == []


async def test_a_webhook_written_into_the_headers_by_hand_is_refused_all_the_same(
    client: RecordingClient,
) -> None:
    builder = _builder(client)
    builder.get_headers_bag().set(WEBHOOK_URL, "https://hooks.example.com/file")
    builder.get_headers_bag().set(WEBHOOK_EVENTS_URL, "https://hooks.example.com/events")

    with pytest.raises(InvalidBuilderConfigurationError, match="webhook"):
        _ = await builder.generate_async()

    assert client.calls == []


def test_no_acknowledgement_is_ever_made_of_an_answer(client: RecordingClient) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="webhook"):
        _ = _builder(client)._async_result(streamed(b"", status=204))
