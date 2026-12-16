"""The client over a real HTTP client and a real server: what reaches the wire."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client import HttpxHttpClient
from xtr_http_client_contracts import MultipartFile
from xtr_http_client_contracts.testing import TestHttpServer

from xtr_gotenberg.builder import Payload
from xtr_gotenberg.client import GotenbergClient
from xtr_gotenberg.exception import ClientError, GotenbergRuntimeError

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator

pytestmark = pytest.mark.anyio

# The fixture server's echo of how a body was framed and of every part it held.
_ECHO: Final = "multipart"
# Long enough for any request on a loopback connection, short enough that a request left
# waiting for a connection nobody gave back fails the test rather than hanging it.
_WAIT_FOR_A_CONNECTION: Final = 5


@pytest.fixture(scope="module")
def server() -> Iterator[TestHttpServer]:
    with TestHttpServer() as running:
        yield running


@pytest.fixture
async def http_client(server: TestHttpServer) -> AsyncIterator[HttpxHttpClient]:
    """A client with one connection to go round, so one not given back is one too few."""
    async with HttpxHttpClient({"base_uri": server.base_uri}, max_host_connections=1) as opened:
        yield opened


async def test_a_form_without_a_file_arrives_as_multipart(http_client: HttpxHttpClient) -> None:
    payload = Payload({"url": "https://example.com", "landscape": "true"}, {})

    async with await GotenbergClient(http_client).call(_ECHO, payload) as response:
        echo = await response.to_array()

    assert str(echo["content-type"]).startswith("multipart/form-data; boundary=")
    assert echo["parts"] == [
        {"name": "url", "filename": None, "content-type": None, "content": "https://example.com"},
        {"name": "landscape", "filename": None, "content-type": None, "content": "true"},
    ]


async def test_a_file_arrives_as_a_file_part(http_client: HttpxHttpClient) -> None:
    payload = Payload({"files": (MultipartFile(b"%PDF-1.7", "a.pdf", "application/pdf"),)}, {})

    async with await GotenbergClient(http_client).call(_ECHO, payload) as response:
        echo = await response.to_array()

    assert echo["parts"] == [
        {
            "name": "files",
            "filename": "a.pdf",
            "content-type": "application/pdf",
            "content": "%PDF-1.7",
        }
    ]


async def test_a_refused_answer_gives_its_connection_back(http_client: HttpxHttpClient) -> None:
    # The route echoes the headers it got, so this one makes a message too long to read whole.
    payload = Payload({}, {"Gotenberg-Trace": "t" * 8192})
    with pytest.raises(ClientError, match="HTTP 404") as refused:
        _ = await GotenbergClient(http_client).call("404", payload)

    async with await http_client.request(
        "GET", _ECHO, max_duration=_WAIT_FOR_A_CONNECTION
    ) as next_response:
        status = next_response.get_status_code()

    # Held until now, the refusal's traceback keeps the refused answer from being collected
    # — which would give its connection back too — so only closing it can have done so.
    del refused
    assert status == 200


async def test_a_client_without_a_base_uri_is_a_runtime_error_naming_the_setting() -> None:
    async with HttpxHttpClient() as http_client:
        with pytest.raises(GotenbergRuntimeError, match="GOTENBERG_DSN"):
            _ = await GotenbergClient(http_client).call(_ECHO, Payload({"url": "x"}, {}))
