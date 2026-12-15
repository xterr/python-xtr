"""Bodies not kept, read off real connections: what they hold, and when they let go."""

from __future__ import annotations

import asyncio
import hashlib
import tempfile
import tracemalloc
from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts.testing import TestHttpServer

from xtr_http_client import HttpxHttpClient
from xtr_http_client.exception import TransportTimeoutError
from xtr_http_client.internal import response_body
from xtr_http_client.internal.httpx_errors import pool_timed_out

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator

pytestmark = pytest.mark.anyio

_MEBIBYTE: Final = 1024 * 1024
_LARGE_BODY: Final = 64 * _MEBIBYTE
_MEMORY_CEILING: Final = 2 * _MEBIBYTE
_READ_SIZE: Final = 65536
# Long enough for any request on a loopback connection, short enough that a request left
# waiting for a connection nobody gave back fails the test rather than hanging it.
_WAIT_FOR_A_CONNECTION: Final = 5
# How long a request finding every connection held waits before giving up — and so, for a
# request that is to be seen waiting, how long it is watched for.
_GIVE_UP_AFTER: Final = 0.25


@pytest.fixture(scope="module")
def server() -> Iterator[TestHttpServer]:
    with TestHttpServer() as running:
        yield running


@pytest.fixture
async def client() -> AsyncIterator[HttpxHttpClient]:
    """A client with one connection to go round, so one not given back is one too few."""
    async with HttpxHttpClient(max_host_connections=1) as opened:
        yield opened


def _never_spooled(*args: object, **kwargs: object) -> object:
    del args, kwargs
    raise AssertionError("a body that is not kept was spooled")


async def test_a_large_body_not_kept_is_read_through_in_bounded_memory_and_no_file(
    server: TestHttpServer,
    client: HttpxHttpClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(tempfile, "SpooledTemporaryFile", _never_spooled)
    monkeypatch.setattr(response_body, "SpooledTemporaryFile", _never_spooled)
    # The pool and its connection are made first, so what is measured is the body alone.
    async with await client.request("GET", f"{server.base_uri}/bytes?size=1"):
        pass
    digest = hashlib.sha256()
    received = 0

    tracemalloc.start()
    try:
        async with await client.request(
            "GET", f"{server.base_uri}/bytes?size={_LARGE_BODY}", buffer=False
        ) as response:
            body = response.get_body()
            while piece := await body.read(_READ_SIZE):
                digest.update(piece)
                received += len(piece)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert received == _LARGE_BODY
    assert (
        digest.hexdigest() == hashlib.sha256(bytes(range(256)) * (_LARGE_BODY // 256)).hexdigest()
    )
    assert peak < _MEMORY_CEILING


async def test_a_body_not_kept_gives_its_connection_back_once_read_to_its_end(
    server: TestHttpServer,
    client: HttpxHttpClient,
) -> None:
    first = await client.request("GET", f"{server.base_uri}/bytes?size={_MEBIBYTE}", buffer=False)
    while await first.get_body().read(_READ_SIZE):
        pass

    async with await client.request(
        "GET", server.base_uri, max_duration=_WAIT_FOR_A_CONNECTION
    ) as second:
        assert second.get_status_code() == 200


async def test_a_body_not_kept_gives_its_connection_back_once_closed_half_read(
    server: TestHttpServer,
    client: HttpxHttpClient,
) -> None:
    async with await client.request(
        "GET", f"{server.base_uri}/bytes?size={4 * _MEBIBYTE}", buffer=False
    ) as first:
        _ = await first.get_body().read(_READ_SIZE)

    async with await client.request(
        "GET", server.base_uri, max_duration=_WAIT_FOR_A_CONNECTION
    ) as second:
        assert second.get_status_code() == 200


async def test_a_request_finding_every_connection_held_gives_up_after_its_timeout(
    server: TestHttpServer,
    client: HttpxHttpClient,
) -> None:
    async with await client.request(
        "GET", f"{server.base_uri}/bytes?size={_MEBIBYTE}", buffer=False, timeout=_GIVE_UP_AFTER
    ):
        with pytest.raises(TransportTimeoutError):
            # A wait the timeout does not bound ends here, as a plain `TimeoutError`.
            async with asyncio.timeout(_WAIT_FOR_A_CONNECTION):
                _ = await client.request("GET", server.base_uri, timeout=_GIVE_UP_AFTER)


async def test_giving_up_on_a_connection_names_the_limit_and_what_holds_it(
    server: TestHttpServer,
    client: HttpxHttpClient,
) -> None:
    async with await client.request(
        "GET", f"{server.base_uri}/bytes?size={_MEBIBYTE}", buffer=False, timeout=_GIVE_UP_AFTER
    ):
        with pytest.raises(TransportTimeoutError) as raised:
            async with asyncio.timeout(_WAIT_FOR_A_CONNECTION):
                _ = await client.request("GET", server.base_uri, timeout=_GIVE_UP_AFTER)

    assert raised.value.reason == pool_timed_out(server.base_uri, 1, _GIVE_UP_AFTER).reason


async def test_a_request_waiting_for_a_connection_takes_the_one_an_answer_gives_back(
    server: TestHttpServer,
    client: HttpxHttpClient,
) -> None:
    async with await client.request(
        "GET",
        f"{server.base_uri}/bytes?size={_MEBIBYTE}",
        buffer=False,
        timeout=_WAIT_FOR_A_CONNECTION,
    ):
        waiting = asyncio.create_task(
            client.request("GET", server.base_uri, timeout=_WAIT_FOR_A_CONNECTION)
        )
        _ = await asyncio.wait({waiting}, timeout=_GIVE_UP_AFTER)
        assert not waiting.done()

    async with await waiting as second:
        assert second.get_status_code() == 200


async def test_a_client_asked_not_to_keep_bodies_reads_each_once(
    server: TestHttpServer,
    client: HttpxHttpClient,
) -> None:
    streaming = client.with_options(buffer=False)

    async with await streaming.request("GET", f"{server.base_uri}/bytes?size=512") as response:
        assert response.get_body().is_seekable() is False
        assert await response.get_content() == bytes(range(256)) * 2
