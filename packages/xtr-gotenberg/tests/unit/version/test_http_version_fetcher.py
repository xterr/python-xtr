from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import pytest
from xtr_http_client import MockHttpClient, MockResponse

from xtr_gotenberg.client import GotenbergClient
from xtr_gotenberg.exception import ClientError
from xtr_gotenberg.value_object.version import Version
from xtr_gotenberg.version import HttpVersionFetcher, VersionFetcherInterface

if TYPE_CHECKING:
    from xtr_http_client_contracts import RequestOptions


def _fetcher(http_client: MockHttpClient) -> HttpVersionFetcher:
    return HttpVersionFetcher(GotenbergClient(http_client))


def test_it_is_a_version_fetcher() -> None:
    assert isinstance(_fetcher(MockHttpClient()), VersionFetcherInterface)


def test_nothing_is_requested_when_it_is_made() -> None:
    client = MockHttpClient()

    _ = _fetcher(client)

    assert client.get_requests_count() == 0


@pytest.mark.anyio
async def test_it_hands_back_the_version_the_gotenberg_client_got() -> None:
    fetcher = _fetcher(MockHttpClient(MockResponse(b"9.13.2\n")))

    assert await fetcher.get() == Version.parse("9.13.2")


@pytest.mark.anyio
async def test_the_version_is_asked_for_once() -> None:
    client = MockHttpClient([MockResponse(b"9.14.0")])
    fetcher = _fetcher(client)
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
    fetcher = _fetcher(client)

    async with asyncio.TaskGroup() as group:
        first = group.create_task(fetcher.get())
        second = group.create_task(fetcher.get())

    assert (first.result(), second.result()) == (Version.parse("9.14.0"),) * 2
    assert client.get_requests_count() == 1


@pytest.mark.anyio
async def test_a_failed_request_is_made_again_next_time() -> None:
    client = MockHttpClient([MockResponse(b"", {"http_code": 503}), MockResponse(b"9.14.0")])
    fetcher = _fetcher(client)
    with pytest.raises(ClientError):
        _ = await fetcher.get()

    assert await fetcher.get() == Version.parse("9.14.0")


def test_callers_on_another_event_loop_wait_on_a_lock_of_their_own() -> None:
    answers = [
        MockResponse(b"", {"http_code": 503}),
        MockResponse(b"", {"http_code": 503}),
        MockResponse(b"9.14.0"),
    ]

    async def answer(_method: str, _url: str, _options: RequestOptions) -> MockResponse:
        # Hands the loop to the other caller while this request is under way.
        await asyncio.sleep(0)
        return answers.pop(0)

    client = MockHttpClient(answer)
    fetcher = _fetcher(client)

    async def two_at_once() -> tuple[Version | BaseException, Version | BaseException]:
        return await asyncio.gather(fetcher.get(), fetcher.get(), return_exceptions=True)

    # On the first loop one caller waits for the other on a lock, and both are refused.
    refused = asyncio.run(two_at_once())

    assert [type(outcome) for outcome in refused] == [ClientError, ClientError]
    assert list(asyncio.run(two_at_once())) == [Version.parse("9.14.0")] * 2
    assert client.get_requests_count() == 3
