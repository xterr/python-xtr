from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import pytest
from xtr_http_client import MockHttpClient, MockResponse
from xtr_http_client_contracts.exception import ServerError

from xtr_gotenberg.exception import VersionCompatibilityError
from xtr_gotenberg.value_object.version import Version
from xtr_gotenberg.version import HttpVersionFetcher, VersionFetcherInterface

if TYPE_CHECKING:
    from xtr_http_client_contracts import RequestOptions


def test_it_is_a_version_fetcher() -> None:
    assert isinstance(HttpVersionFetcher(MockHttpClient()), VersionFetcherInterface)


def test_nothing_is_requested_when_it_is_made() -> None:
    client = MockHttpClient()

    _ = HttpVersionFetcher(client)

    assert client.get_requests_count() == 0


@pytest.mark.anyio
async def test_it_reads_the_version_gotenberg_answers_with() -> None:
    fetcher = HttpVersionFetcher(MockHttpClient(MockResponse(b"9.14.0\n")))

    assert await fetcher.get() == Version.parse("9.14.0")


@pytest.mark.anyio
async def test_an_answer_that_is_not_text_is_refused_as_no_version() -> None:
    fetcher = HttpVersionFetcher(MockHttpClient(MockResponse(b"\xff\xfe")))

    with pytest.raises(VersionCompatibilityError):
        _ = await fetcher.get()


@pytest.mark.anyio
async def test_it_gets_the_version_route_under_the_base_uri() -> None:
    requested: list[tuple[str, str]] = []

    def answer(method: str, url: str, _options: RequestOptions) -> MockResponse:
        requested.append((method, url))
        return MockResponse(b"9.14.0")

    fetcher = HttpVersionFetcher(MockHttpClient(answer, base_uri="http://gotenberg:3000/pdf/"))

    _ = await fetcher.get()

    assert requested == [("GET", "http://gotenberg:3000/pdf/version")]


@pytest.mark.anyio
async def test_the_version_is_asked_for_once() -> None:
    client = MockHttpClient([MockResponse(b"9.14.0")])
    fetcher = HttpVersionFetcher(client)
    _ = await fetcher.get()

    assert await fetcher.get() == Version.parse("9.14.0")
    assert client.get_requests_count() == 1


@pytest.mark.anyio
async def test_callers_asking_at_once_share_one_request() -> None:
    async def answer(_method: str, _url: str, _options: RequestOptions) -> MockResponse:
        # Hands the loop to the other caller while this request is under way.
        await asyncio.sleep(0)
        return MockResponse(b"9.14.0")

    client = MockHttpClient(answer)
    fetcher = HttpVersionFetcher(client)

    async with asyncio.TaskGroup() as group:
        first = group.create_task(fetcher.get())
        second = group.create_task(fetcher.get())

    assert (first.result(), second.result()) == (Version.parse("9.14.0"),) * 2
    assert client.get_requests_count() == 1


@pytest.mark.anyio
async def test_a_failed_request_is_made_again_next_time() -> None:
    client = MockHttpClient([MockResponse(b"", {"http_code": 503}), MockResponse(b"9.14.0")])
    fetcher = HttpVersionFetcher(client)
    with pytest.raises(ServerError):
        _ = await fetcher.get()

    assert await fetcher.get() == Version.parse("9.14.0")
