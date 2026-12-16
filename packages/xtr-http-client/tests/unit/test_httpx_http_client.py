from __future__ import annotations

import asyncio
import io
import re
import time
from pathlib import Path
from typing import IO, TYPE_CHECKING, Final, Self, cast, final, override

import anyio
import httpx
import pytest
from xtr_http_client_contracts import MultipartFile
from xtr_http_message import Request

from xtr_http_client import HttpxHttpClient
from xtr_http_client.exception import InvalidArgumentError, TransportError, TransportTimeoutError
from xtr_http_client.httpx_http_client import (
    _basic_credentials,
    _hops,
    _seconds,
)
from xtr_http_client.internal.httpx_clients import _key

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine

    from xtr_http_client_contracts import RequestOptions

    type _Handler = Callable[[httpx.Request], Coroutine[None, None, httpx.Response]]

pytestmark = pytest.mark.anyio

_LARGE: Final = 64 * 1024 * 1024
_BLOCK: Final = bytes(range(256)) * 256
_TICK: Final = 0.001
_MAX_LAG: Final = 0.05


def _answering(client: HttpxHttpClient, handler: _Handler) -> None:
    """Put a client answering from ``handler`` in this loop's pool the client would reach for."""
    _through(client, httpx.MockTransport(handler))


def _through(client: HttpxHttpClient, transport: httpx.AsyncBaseTransport) -> None:
    """Put a client sending through ``transport`` in this loop's pool the client would reach for."""
    key = _key(client._default_options)
    pools = client._clients._clients.setdefault(asyncio.get_running_loop(), {})
    pools[key] = httpx.AsyncClient(transport=transport, follow_redirects=False)


@final
class _Discarding(httpx.AsyncBaseTransport):
    """A server reading every byte of a request body and keeping none of them."""

    def __init__(self) -> None:
        self.received = 0

    @override
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        async for chunk in cast("httpx.AsyncByteStream", request.stream):
            self.received += len(chunk)

        return httpx.Response(204)


@final
class _SlowDisk:
    """A file on a disk taking a millisecond to answer each read, as a busy one does."""

    def __init__(self, file: IO[bytes]) -> None:
        self._file = file

    def read(self, size: int) -> bytes:
        time.sleep(_TICK)
        return self._file.read(size)

    def seek(self, offset: int, whence: int = 0) -> int:
        return self._file.seek(offset, whence)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *raised: object) -> None:
        self._file.close()


class _Unseekable(io.BytesIO):
    """A file object read once, from where it stands, as a pipe is."""

    @override
    def seekable(self) -> bool:
        return False


async def _measure_lag(done: asyncio.Event, gaps: list[float]) -> None:
    """How late the loop comes back to a task sleeping a millisecond, until ``done``."""
    loop = asyncio.get_running_loop()
    while not done.is_set():
        before = loop.time()
        await asyncio.sleep(_TICK)
        gaps.append(loop.time() - before - _TICK)


# ── the credentials sent ────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("basic", "expected"),
    [
        ("user:password", ("user", "password")),
        ("user", ("user", "")),
        (("user", "password"), ("user", "password")),
        (("user",), ("user", "")),
    ],
)
def test_basic_credentials_are_read_in_every_shape_the_contract_allows(
    basic: object,
    expected: tuple[str, str],
) -> None:
    assert _basic_credentials({"auth_basic": basic}, []) == expected


def test_no_credentials_are_sent_where_the_request_already_has_an_authorization() -> None:
    headers = [("Authorization", "Bearer from-the-request")]

    assert _basic_credentials({"auth_basic": "user:password"}, headers) is None


def test_no_credentials_are_sent_where_none_were_asked_for() -> None:
    assert _basic_credentials({}, []) is None


# ── the limits a request is held to ─────────────────────────────────────────


@pytest.mark.parametrize(("given", "expected"), [(0.0, None), (0, None), (1.5, 1.5), ("x", None)])
def test_a_limit_of_zero_is_no_limit(given: object, expected: float | None) -> None:
    assert _seconds(given) == expected


@pytest.mark.parametrize(("given", "expected"), [(20, 20), (0, 0), (-1, 0), ("x", 0)])
def test_fewer_than_no_hops_is_no_hops(given: object, expected: int) -> None:
    assert _hops(given) == expected


# ── the client itself ───────────────────────────────────────────────────────


async def test_a_head_that_outlasts_the_whole_duration_is_a_timeout() -> None:
    async def slowly(request: httpx.Request) -> httpx.Response:
        del request
        await anyio.sleep(1)

        return httpx.Response(200)

    client = HttpxHttpClient()
    _answering(client, slowly)

    with pytest.raises(TransportTimeoutError, match="Maximum duration reached"):
        _ = await client.request("GET", "http://example.test/", max_duration=0.05)

    await client.aclose()


async def test_a_client_closes_its_connections_when_its_block_ends() -> None:
    async with HttpxHttpClient() as client:
        pool = client._clients.for_options(client._default_options)

    assert pool.is_closed


async def test_a_scoped_client_shares_the_connections_of_the_one_it_came_from() -> None:
    client = HttpxHttpClient()
    scoped = client.with_options(base_uri="http://example.test/")

    assert scoped is not client
    assert scoped._clients is client._clients

    await client.aclose()


async def test_a_request_is_refused_before_anything_is_sent_for_an_invalid_method() -> None:
    client = HttpxHttpClient()

    with pytest.raises(InvalidArgumentError, match="only uppercase letters"):
        _ = await client.request("get", "http://example.test/")

    await client.aclose()


async def test_the_default_options_a_client_was_built_with_are_refused_when_unknown() -> None:
    unknown = cast("RequestOptions", cast("object", {"capture_peer_cert": True}))

    with pytest.raises(InvalidArgumentError, match="Unsupported option"):
        _ = HttpxHttpClient(unknown)


async def test_a_request_carries_the_method_and_headers_it_was_given() -> None:
    seen: list[httpx.Request] = []

    async def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)

        return httpx.Response(204)

    client = HttpxHttpClient()
    _answering(client, record)

    response = await client.request("GET", "http://example.test/", headers={"Foo": "baR"})

    assert response.get_status_code() == 204
    assert seen[0].headers["foo"] == "baR"
    assert seen[0].headers["host"] == "example.test"

    await client.aclose()


async def test_an_unknown_option_is_refused_rather_than_quietly_obeyed() -> None:
    client = HttpxHttpClient()
    unknown = cast("RequestOptions", cast("object", {"capture_peer_cert": True}))

    with pytest.raises(InvalidArgumentError, match="Unsupported option"):
        _ = await client.send_request(Request("GET", "http://example.test/"), **unknown)

    await client.aclose()


async def test_one_requests_resolve_does_not_pin_the_next() -> None:
    seen: list[httpx.Request] = []

    async def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)

        return httpx.Response(204)

    client = HttpxHttpClient()
    _answering(client, record)
    pinned = {"example.test": "127.0.0.1"}
    async with await client.request("GET", "http://example.test/", resolve=pinned):
        pass
    async with await client.request("GET", "http://example.test/"):
        pass

    assert [request.url.host for request in seen] == ["127.0.0.1", "example.test"]

    await client.aclose()


async def test_a_307_is_not_followed_with_a_file_object_that_cannot_seek() -> None:
    asked: list[str] = []

    async def redirect_once(request: httpx.Request) -> httpx.Response:
        asked.append(request.url.path)
        if len(asked) == 1:
            return httpx.Response(307, headers={"Location": "/again"})

        return httpx.Response(204)

    client = HttpxHttpClient()
    _answering(client, redirect_once)
    body = {"data": _Unseekable(b"read once"), "notes": MultipartFile(b"notes", "notes.txt")}

    with pytest.raises(TransportError, match=re.escape('"http://example.test/again"')):
        _ = await client.request("POST", "http://example.test/", body=body)

    assert asked == ["/"]

    await client.aclose()


async def test_a_reset_keeps_every_pool_open() -> None:
    async def answer(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(204)

    client = HttpxHttpClient()
    _answering(client, answer)
    pool = client._clients.for_options(client._default_options)

    await client.reset()

    assert client._clients.for_options(client._default_options) is pool
    assert not pool.is_closed

    await client.aclose()


# ── a large upload ──────────────────────────────────────────────────────────


async def test_a_large_file_is_uploaded_without_holding_up_the_event_loop(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    scan = tmp_path / "scan.bin"
    with scan.open("wb") as file:
        for _ in range(_LARGE // len(_BLOCK)):
            _ = file.write(_BLOCK)
    opening = Path.open

    def slowly(path: Path, mode: str = "r") -> _SlowDisk:
        return _SlowDisk(opening(path, mode))

    monkeypatch.setattr(Path, "open", slowly)
    transport = _Discarding()
    client = HttpxHttpClient()
    _through(client, transport)
    done = asyncio.Event()
    gaps: list[float] = []

    async with asyncio.TaskGroup() as group:
        _ = group.create_task(_measure_lag(done, gaps))
        body = {"scan": MultipartFile(scan, "scan.bin")}
        async with await client.request("POST", "http://example.test/", body=body) as response:
            assert response.get_status_code() == 204
        done.set()

    assert transport.received > _LARGE
    assert max(gaps) < _MAX_LAG

    await client.aclose()
