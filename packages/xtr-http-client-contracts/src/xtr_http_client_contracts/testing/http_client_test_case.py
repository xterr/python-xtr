"""The conformance suite every client implementation runs against itself.

Subclass :class:`HttpClientTestCase`, return a client from ``create_client``, and the whole
suite runs against the fixture server. Nothing here is specific to one client: every assertion
is something the contract promises, so a client that passes is one a caller can hold through
the interface alone.

The suite is one class on purpose — it is the contract read as behaviour, and a reader checking
whether their client conforms reads it top to bottom. Splitting it by topic would only move the
reading around. (allow: SIZE_OK — one conformance suite, one file.)

What came from the reference suite, test by test. "ported" means the same calls and the same
assertions; "translated" says what had to change for an async client whose ``request()``
returns once the status line and the headers are in; "removed" names the feature the contract
dropped, which took the test with it.

==================================  ==========================================================
``testGetRequest``                  translated: eager request
``testHeadRequest``                 translated: eager request, and the body kept
``testNonBufferedGetRequest``       ported
``testBufferSink``                  no counterpart: the sink is a writable stream resource,
                                    which an async client has no equivalent of
``testConditionalBuffering``        removed: ``buffer`` takes no callback
``testReentrantBufferCallback``     removed: ``buffer`` takes no callback
``testThrowingBufferCallback``      removed: ``buffer`` takes no callback
``testUnsupportedOption``           translated: an unsupported option is a ``TransportError``
``testHttpVersion``                 translated: ``http_version`` is the version as text
``testChunkedEncoding``             translated: the fixture's chunked body
``testClientError``                 translated: eager request, without the streamed half
``testIgnoreErrors``                ported
``testDnsError``                    translated: eager request
``testInlineAuth``                  translated: the fixture's ``AUTH_USER`` / ``AUTH_PW``
``testBadRequestBody``              translated: eager request
``test304``                         translated: the body kept
``testRedirects``                   translated: parametrized, and the header filter names
                                    ``Content-Type`` because the fixture declares a length
``testInvalidRedirect``             translated: the status is raised by reading the content
``testRelativeRedirects``           ported
``testRedirect307``                 ported
``testMaxRedirects``                translated: the status is raised by reading the content
``testStream``                      removed: no chunk streaming
``testAddToStream``                 removed: no chunk streaming
``testCompleteTypeError``           removed: no chunk streaming
``testOnProgress``                  removed: no progress callback
``testPostJson``                    ported
``testPostArray``                   ported
``testPostResource``                translated: an ``AsyncIterable[bytes]`` body
``testPostCallback``                translated: an ``AsyncIterable[bytes]`` body
``testCancel``                      ported
``testInfoOnCanceledResponse``      ported
``testCancelInStream``              removed: no chunk streaming
``testOnProgressCancel``            removed: no progress callback
``testOnProgressError``             removed: no progress callback
``testResolve``                     translated: eager request
``testIdnResolve``                  ported
``testIPv6Resolve``                 translated: a second server, started by the test
``testNotATimeout``                 ported
``testTimeoutOnAccess``             translated: eager request
``testTimeoutIsNotAFatalError``     ported
``testTimeoutOnStream``             removed: no chunk streaming
``testUncheckedTimeoutThrows``      removed: no chunk streaming
``testTimeoutWithActiveConcurrentStream``  translated: two servers, started by the test
``testTimeoutOnInitialize``         translated: eager request
``testTimeoutOnDestruct``           translated: eager request — the timeouts are reported
                                    where the requests are made, not where they are released
``testDestruct``                    translated: the ``async with`` exit frees the transfer
``testGetContentAfterDestruct``     removed: releasing a response raises no status
``testGetEncodedContentAfterDestruct``  removed: releasing a response raises no status
``testProxy``                       translated: the ``proxy`` option alone
``testNoProxy``                     translated: ``http_proxy`` and ``no_proxy``, patched into
                                    the environment rather than written to it
``testAutoEncodingRequest``         ported
``testBaseUri``                     ported
``testQuery``                       ported
``testInformationalResponse``       ported
``testInformationalResponseStream`` removed: no chunk streaming
``testUserlandEncodingRequest``     ported
``testGzipBroken``                  ported
``testMaxDuration``                 ported
``testMaxConnectDurationInfo``      removed: the connect limit is not in the transfer info
``testMaxConnectDuration``          translated: eager request
``testWithOptions``                 ported
``testBindToPort``                  removed: no ``bindto`` option
``testBindToPortV6``                removed: no ``bindto`` option
==================================  ==========================================================

63 reference methods: 44 here, 18 removed with the features they test, 1 with no counterpart.

Twenty-eight tests are the contract's own additions, with nothing behind them in the reference
suite:

``test_body_stream``
    Reads the body through the message's stream rather than in one go.
``test_buffered_body_reads_again``
    A body kept, as asked for outright, reads as often as it is asked to.
``test_non_buffered_body_reads_forward_once``
    A body not kept reads on from where it got to, never from the start again.
``test_non_buffered_body_streams_a_large_body``
    A body not kept, larger than a kept one holds in memory, arrives whole piece by piece.
``test_send_request_prefers_the_request_headers``
    A header the request carries wins; the options fill the names it lacks.
``test_send_request_resolves_a_relative_request_uri``
    A relative request URI is resolved against ``base_uri``.
``test_send_request_merges_the_query_option``
    ``query`` is merged into the URI the request came with.
``test_send_request_applies_auth_bearer_only_without_one``
    ``auth_bearer`` fills an Authorization the request has none of, and replaces none.
``test_send_request_refuses_a_body_on_both``
    A request with a body plus a ``body`` option is refused, word for word.
``test_request_is_send_request_of_the_same_request``
    ``request()`` answers as ``send_request`` of the same request does.
``test_post_multipart``
    A form holding a file is sent as multipart, each part echoed back.
``test_post_multipart_with_an_unnamed_file``
    A file with no name goes as ``unknown``, typed ``application/octet-stream``.
``test_post_multipart_keeps_the_callers_boundary``
    A caller-set multipart content type keeps its boundary.
``test_post_form_without_a_file_stays_url_encoded``
    A form holding no file is still url-encoded.
``test_post_multipart_form_without_files_when_the_caller_names_a_boundary``
    A form holding no file goes as multipart once the caller names a boundary.
``test_post_multipart_file_from_a_path``
    A ``MultipartFile`` naming a path sends the file, under the name it was given.
``test_post_multipart_file_from_bytes``
    A ``MultipartFile`` of bytes sends them as a file.
``test_post_multipart_file_from_an_async_iterable``
    A ``MultipartFile`` produced in pieces arrives as one part.
``test_post_multipart_file_types_itself_after_its_name``
    An untyped file is typed after its name, else as bytes; a typed one keeps its type.
``test_post_multipart_file_among_plain_fields``
    Plain values beside a file are parts as they are in any multipart form, in order.
``test_post_multipart_files_repeated_under_one_name``
    A list of ``MultipartFile`` is one part per file under the one name, in the list's order.
``test_post_multipart_files_refuse_plain_values_beside_them``
    A list holding a file beside a plain value is refused before any of the body is produced.
``test_post_multipart_file_keeps_the_callers_boundary``
    A caller-set multipart content type keeps its boundary.
``test_post_multipart_file_refuses_a_missing_path_before_sending``
    A path naming no file is refused before any of the body is produced.
``test_post_multipart_file_of_known_size_declares_its_length``
    Parts of known sizes make a body sent with a ``Content-Length``.
``test_post_multipart_file_from_an_async_iterable_is_sent_chunked``
    A part of unknown size makes a body sent chunked.
``test_redirect_307_resends_a_multipart_file_it_can_read_again``
    A 307 sends a file named by its path again.
``test_redirect_307_refuses_to_resend_a_stream``
    A 307 cannot have a body produced as it went sent again, and says so.
"""

from __future__ import annotations

import asyncio
import gzip
import hashlib
import io
import json
import re
import time
from collections.abc import Mapping
from typing import TYPE_CHECKING, ClassVar, Protocol, cast

import pytest
from xtr_http_message import Request

from xtr_http_client_contracts.exception import (
    ClientError,
    InvalidArgumentError,
    RedirectionError,
    TransportError,
    TransportTimeoutError,
)
from xtr_http_client_contracts.multipart_file import MultipartFile

from .test_http_server import TestHttpServer

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator, Sequence
    from pathlib import Path

    from xtr_http_client_contracts.http_client_interface import HttpClientInterface
    from xtr_http_client_contracts.http_response_interface import HttpResponseInterface
    from xtr_http_client_contracts.request_options import RequestOptions

__all__ = ["HttpClientTestCase"]


_HOST = "localhost"
_IPV6_HOST = "::1"

# A name reserved for documentation, pinned to the fixture server by the `resolve` option.
_PINNED_HOST = "pinned.example"

# The hops of a redirect chain, as the reference suite reads them out of `response_headers`:
# the status lines, where each hop pointed, and what each hop answered with. The fixture's
# echo routes declare a length, so the filter names `Content-Type` rather than any `Cont`
# header.
_CHAIN_FIELDS = ("HTTP", "Location:", "Content-Type:")

# The echo entry no two connections agree on: the port the client's end of the connection
# was given, which the operating system picks afresh every time.
_CLIENT_PORT = "REMOTE_PORT"

# Matched word for word, because the contract quotes this refusal rather than describing it.
_BOTH_BODIES = (
    'Define either the request body or the "body" or "json" option, setting both is not supported.'
)

# The first bytes of a PNG: a line ending and a byte past ASCII, which a multipart body must
# carry through untouched.
_PHOTO = b"\x89PNG\r\n\x1a\n"

# Past the 2 MiB a kept body holds in memory, and a whole number of turns of the fixture's
# repeating pattern of the 256 byte values.
_LARGE_BODY = 5 * 1024 * 1024
_READ_SIZE = 65536


class _NamedNode(Protocol):
    """The collected test, as much of it as the skip list needs."""

    name: str


class _RunningTest(Protocol):
    """What the runner tells a fixture about the test it is running for.

    The runner leaves this untyped, and the suite will not loosen its own checking to read
    one string: this says what is actually there and nothing else.
    """

    @property
    def node(self) -> _NamedNode: ...


def _decode_object(content: bytes) -> Mapping[str, object]:
    """``content`` read as the JSON object it is.

    The standard library's decoder answers anything at all; saying here what the suite asks of
    it keeps that looseness to one place.
    """
    return cast("Mapping[str, object]", cast("object", json.loads(content)))


def _without_client_port(echo: Mapping[str, object]) -> Mapping[str, object]:
    """``echo`` without the port the request came from.

    Every connection is given a port of its own, so two echoes of the same request differ
    there and nowhere else; dropping it is what leaves the rest comparable.
    """
    return {name: value for name, value in echo.items() if name != _CLIENT_PORT}


def _expect[T](value: object, kind: type[T]) -> T:
    """``value``, once it is a ``kind``; the transfer info comes out of the contract untyped."""
    if not isinstance(value, kind):
        raise TypeError(f"expected {kind.__name__}, got {value!r}")
    return value


def _info[T](response: HttpResponseInterface, key: str, kind: type[T]) -> T:
    """The ``key`` entry of ``response``'s info, narrowed to ``kind``."""
    return _expect(response.get_info(key), kind)


def _info_map(response: HttpResponseInterface) -> Mapping[str, object]:
    """Every entry of ``response``'s info at once."""
    return cast("Mapping[str, object]", _expect(response.get_info(), Mapping))


def _info_lines(response: HttpResponseInterface) -> list[str]:
    """The ``response_headers`` entry, as the lines it holds."""
    lines = cast("Sequence[object]", response.get_info("response_headers"))
    return [_expect(line, str) for line in lines]


def _chain(response: HttpResponseInterface) -> list[str]:
    """Where every hop of a redirect chain went, and what it answered with."""
    return [line for line in _info_lines(response) if line.startswith(_CHAIN_FIELDS)]


def _header(response: HttpResponseInterface, name: str) -> Sequence[str]:
    """Every value under ``name``, matched without regard to case."""
    wanted = name.lower()
    headers = response.get_headers()
    for key, values in headers.items():
        if key.lower() == wanted:
            return values
    raise AssertionError(f"no {name} header among {sorted(headers)}")


async def _parts(*parts: bytes) -> AsyncIterator[bytes]:
    """``parts`` as a body produced piece by piece."""
    for part in parts:
        yield part


async def _not_bytes() -> AsyncIterator[bytes]:
    """A body yielding something that is not bytes, which no client can send."""
    yield cast("bytes", cast("object", []))


async def _watched(started: list[bool], *parts: bytes) -> AsyncIterator[bytes]:
    """``parts`` as a body produced piece by piece, noting in ``started`` once it is asked for."""
    started.append(True)
    for part in parts:
        yield part


def _text_part(name: str, content: str) -> dict[str, object]:
    """A plain value's part, as the multipart echo answers it."""
    return {"name": name, "filename": None, "content-type": None, "content": content}


def _file_part(name: str, filename: str, content_type: str, content: bytes) -> dict[str, object]:
    """A file's part, as the multipart echo answers it: the content decoded byte for byte."""
    return {
        "name": name,
        "filename": filename,
        "content-type": content_type,
        "content": content.decode("latin-1"),
    }


class HttpClientTestCase:
    """What every client that satisfies the contract does, run against the fixture server.

    Subclass it and return the client under test::

        class TestMyClient(HttpClientTestCase):
            def create_client(self) -> HttpClientInterface:
                return MyClient()

    A client that cannot honour part of the contract yet names the tests it skips and why::

        class TestMyClient(HttpClientTestCase):
            skipped_tests: ClassVar[Mapping[str, str]] = {
                "test_ipv6_resolve": "no IPv6 in this environment",
            }

    The suite starts the fixture server once for the whole session, on a free port, and
    points every test at it through :attr:`base_uri` and :attr:`port`; the few tests that need
    a second server start and stop one themselves. A subclass adding tests of its own reads
    the same two attributes.
    """

    __test__: ClassVar[bool] = False  # the suite is a base class, not a test case of its own

    pytestmark: ClassVar[pytest.MarkDecorator] = pytest.mark.anyio

    skipped_tests: ClassVar[Mapping[str, str]] = {}
    """Test names to skip, mapped to why. A parametrized test is named without its parameter."""

    port: int = 0
    """The port the session's fixture server listens on, set before every test."""

    base_uri: str = ""
    """The origin of the session's fixture server, set before every test."""

    @pytest.fixture(scope="session", autouse=True)
    @staticmethod
    def fixture_server() -> Iterator[TestHttpServer]:
        """The server every test points at, listening for the whole session."""
        with TestHttpServer() as server:
            yield server

    @pytest.fixture(autouse=True)
    def _point_at_fixture_server(self, fixture_server: TestHttpServer) -> None:
        """Aim this test at wherever the session's fixture server was given a port."""
        self.port = fixture_server.port
        self.base_uri = f"http://{_HOST}:{self.port}"

    @pytest.fixture(autouse=True)
    def _skip_if_unsupported(self, request: pytest.FixtureRequest) -> None:
        """Skip a test this client has declared it does not satisfy."""
        running = cast("_RunningTest", cast("object", request))
        reason = self.skipped_tests.get(running.node.name.partition("[")[0])
        if reason is not None:
            pytest.skip(reason)

    def create_client(self) -> HttpClientInterface:
        """Return the client the suite is to run against.

        Returns:
            A client, freshly made: a test may cancel transfers or exhaust a connection pool,
            so no two tests share one.
        """
        raise NotImplementedError("a subclass returns the client under test")

    async def test_get_request(self) -> None:
        """A plain GET: the status and headers are in, and the body decodes to what was sent."""
        client = self.create_client()
        data = object()
        response = await client.request(
            "GET",
            self.base_uri,
            headers={"Foo": "baR"},
            user_data=data,
        )

        assert _info_lines(response)
        assert _info_map(response)["user_data"] is data
        assert response.get_status_code() == 200

        info = _info_map(response)
        assert info["error"] is None
        assert info["redirect_count"] == 0
        assert _info_lines(response)[0] == "HTTP/1.1 200 OK"
        assert info["url"] == f"{self.base_uri}/"

        assert _header(response, "content-type") == ["application/json"]

        body = _decode_object(await response.get_content())
        assert body == await response.to_array()

        assert body["SERVER_PROTOCOL"] == "HTTP/1.1"
        assert body["REQUEST_URI"] == "/"
        assert body["REQUEST_METHOD"] == "GET"
        assert body["HTTP_HOST"] == f"{_HOST}:{self.port}"
        assert body["HTTP_FOO"] == "baR"

        broken = await client.request("GET", f"{self.base_uri}/length-broken")

        with pytest.raises(TransportError):
            _ = await broken.get_content()

    async def test_body_stream(self) -> None:
        """The body is also the message's stream, which reads the same bytes.

        Nothing in the reference suite reads a response that way — it has no streamed body
        on the message — so this is the contract's own addition.
        """
        client = self.create_client()
        response = await client.request("GET", self.base_uri, headers={"Foo": "baR"})

        content = await response.get_content()
        body = response.get_body()

        assert await body.get_contents() == content
        await body.rewind()
        assert await body.read(len(content)) == content

    async def test_head_request(self) -> None:
        """A HEAD answers headers describing a body it does not send."""
        client = self.create_client()
        response = await client.request("HEAD", f"{self.base_uri}/head", headers={"Foo": "baR"})

        assert _info_lines(response)
        assert response.get_status_code() == 200
        assert _info_lines(response)[0] == "HTTP/1.1 200 OK"

        assert _header(response, "content-type") == ["application/json"]
        assert int(_header(response, "content-length")[0]) > 0

        assert await response.get_content() == b""

    async def test_non_buffered_get_request(self) -> None:
        """A body not kept is read whole once, and is gone once it has been."""
        client = self.create_client()
        response = await client.request(
            "GET",
            self.base_uri,
            buffer=False,
            headers={"Foo": "baR"},
        )

        body = await response.to_array()
        assert body["HTTP_FOO"] == "baR"

        with pytest.raises(TransportError):
            _ = await response.get_content()

    async def test_buffered_body_reads_again(self) -> None:
        """A body kept, as asked for outright, reads as often as it is asked to."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/chunked", buffer=True)

        assert await response.get_content() == b"chunked data works!"
        assert await response.get_content() == b"chunked data works!"

        body = response.get_body()
        await body.rewind()
        assert await body.get_contents() == b"chunked data works!"

    async def test_non_buffered_body_reads_forward_once(self) -> None:
        """A body not kept reads on from where it got to, and never from the start again.

        Reading it whole once some of it has been read is refused — by the response with a
        transport error, by the stream as any stream refuses what it cannot do — and so is
        rewinding it; neither costs the reader its place.
        """
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/chunked", buffer=False)
        body = response.get_body()

        assert body.is_seekable() is False
        first = await body.read(8)
        assert first

        with pytest.raises(TransportError):
            _ = await response.get_content()
        with pytest.raises(RuntimeError):
            _ = await body.get_contents()
        with pytest.raises(RuntimeError):
            await body.rewind()

        rest = b""
        while piece := await body.read(8):
            rest += piece
        assert first + rest == b"chunked data works!"

    async def test_non_buffered_body_streams_a_large_body(self) -> None:
        """A body not kept, larger than a kept one holds in memory, arrives whole in pieces."""
        client = self.create_client()
        response = await client.request(
            "GET",
            f"{self.base_uri}/bytes?size={_LARGE_BODY}",
            buffer=False,
        )
        body = response.get_body()

        digest = hashlib.sha256()
        received = 0
        while piece := await body.read(_READ_SIZE):
            digest.update(piece)
            received += len(piece)

        assert received == _LARGE_BODY
        expected = hashlib.sha256(bytes(range(256)) * (_LARGE_BODY // 256))
        assert digest.hexdigest() == expected.hexdigest()

    async def test_unsupported_option(self) -> None:
        """An option the client has never heard of is refused, never quietly obeyed."""
        client = self.create_client()
        unknown = cast("RequestOptions", cast("object", {"capture_peer_cert": 1.0}))

        with pytest.raises(TransportError):
            _ = await client.request("GET", self.base_uri, **unknown)

    async def test_http_version(self) -> None:
        """Asking for HTTP/1.0 sends HTTP/1.0, which the echo answers with."""
        client = self.create_client()
        response = await client.request("GET", self.base_uri, http_version="1.0")

        assert response.get_status_code() == 200
        assert _info_lines(response)[0] == "HTTP/1.0 200 OK"

        body = await response.to_array()

        assert body["SERVER_PROTOCOL"] == "HTTP/1.0"
        assert body["REQUEST_METHOD"] == "GET"
        assert body["REQUEST_URI"] == "/"

    async def test_chunked_encoding(self) -> None:
        """A chunked body is reassembled; framing that stops mid-chunk fails the transfer."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/chunked")

        assert _header(response, "transfer-encoding") == ["chunked"]
        assert await response.get_content() == b"chunked data works!"

        response = await client.request("GET", f"{self.base_uri}/chunked-broken")

        with pytest.raises(TransportError):
            _ = await response.get_content()

    async def test_client_error(self) -> None:
        """A 404 is an answer: told about when asked for, readable when not."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/404")

        assert _info(response, "http_code", int) == 404

        with pytest.raises(ClientError):
            _ = await response.get_content()

        assert response.get_status_code() == 404
        assert _header(response, "content-type") == ["application/json"]
        assert await response.get_content(throw=False)

    async def test_ignore_errors(self) -> None:
        """Reading the status of a 404 is not being told about it."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/404")

        assert response.get_status_code() == 404

    async def test_dns_error(self) -> None:
        """A host that will not resolve fails the request, and fails it again on a retry."""
        client = self.create_client()

        with pytest.raises(TransportError):
            _ = await client.request("GET", f"{self.base_uri}/301/bad-tld")

        with pytest.raises(TransportError):
            _ = await client.request("GET", f"{self.base_uri}/301/bad-tld")

    async def test_inline_auth(self) -> None:
        """Credentials in the URL are sent as basic credentials, decoded as given."""
        client = self.create_client()
        response = await client.request("GET", f"http://foo:bar%3Dbar@{_HOST}:{self.port}")

        body = await response.to_array()

        assert body["AUTH_USER"] == "foo"
        assert body["AUTH_PW"] == "bar=bar"

    async def test_bad_request_body(self) -> None:
        """A body producing something that is not bytes fails the request."""
        client = self.create_client()

        with pytest.raises(TransportError):
            _ = await client.request("POST", f"{self.base_uri}/", body=_not_bytes())

    async def test_304(self) -> None:
        """A 304 carries no body, whatever length it declares."""
        client = self.create_client()
        response = await client.request(
            "GET", f"{self.base_uri}/304", headers={"If-Match": '"abc"'}
        )

        assert response.get_status_code() == 304
        assert await response.get_content(throw=False) == b""

    @pytest.mark.parametrize("headers", [{}, {"Content-Length": "7"}])
    async def test_redirects(self, headers: Mapping[str, str]) -> None:
        """A chain is followed as GET, and credentials come back when it returns home."""
        client = self.create_client()
        response = await client.request(
            "POST",
            f"{self.base_uri}/301",
            auth_basic="foo:bar",
            headers=headers,
            body=_parts(b"foo=bar"),
        )

        body = await response.to_array()
        assert body["REQUEST_METHOD"] == "GET"
        assert body["HTTP_AUTHORIZATION"] == "Basic Zm9vOmJhcg=="
        assert _info(response, "url", str) == f"{self.base_uri}/"

        assert _info(response, "redirect_count", int) == 2
        assert response.get_info("redirect_url") is None

        assert _chain(response) == [
            "HTTP/1.1 301 Moved Permanently",
            f"Location: http://127.0.0.1:{self.port}/302",
            "Content-Type: application/json",
            "HTTP/1.1 302 Found",
            f"Location: {self.base_uri}/",
            "Content-Type: application/json",
            "HTTP/1.1 200 OK",
            "Content-Type: application/json",
        ]

    async def test_invalid_redirect(self) -> None:
        """A Location nothing can be made of is left as the 3xx it came on."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/301/invalid")

        assert response.get_status_code() == 301
        assert _header(response, "location") == ["//?foo=bar"]
        assert _info(response, "redirect_count", int) == 0
        assert response.get_info("redirect_url") is None

        with pytest.raises(RedirectionError):
            _ = await response.get_content()

    async def test_relative_redirects(self) -> None:
        """A relative Location is resolved; following none leaves it to be read."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/302/relative")

        body = await response.to_array()

        assert body["REQUEST_URI"] == "/"
        assert response.get_info("redirect_url") is None

        response = await client.request("GET", f"{self.base_uri}/302/relative", max_redirects=0)

        assert response.get_status_code() == 302
        assert _info(response, "redirect_url", str) == f"{self.base_uri}/"

    async def test_redirect_307(self) -> None:
        """A 307 keeps the method and the body, once it is followed."""
        client = self.create_client()

        response = await client.request(
            "POST",
            f"{self.base_uri}/307",
            body=_parts(b"foo=bar"),
            max_redirects=0,
        )

        assert response.get_status_code() == 307

        response = await client.request("POST", f"{self.base_uri}/307", body="foo=bar")

        assert await response.to_array() == {"foo": "bar", "REQUEST_METHOD": "POST"}

    async def test_max_redirects(self) -> None:
        """One hop too few ends on the 3xx, saying where it would have gone."""
        client = self.create_client()
        response = await client.request(
            "GET",
            f"{self.base_uri}/301",
            max_redirects=1,
            auth_basic="foo:bar",
        )

        with pytest.raises(RedirectionError):
            _ = await response.get_content()

        assert response.get_status_code() == 302
        assert _info(response, "redirect_count", int) == 1
        assert _info(response, "redirect_url", str) == f"{self.base_uri}/"

        assert _chain(response) == [
            "HTTP/1.1 301 Moved Permanently",
            f"Location: http://127.0.0.1:{self.port}/302",
            "Content-Type: application/json",
            "HTTP/1.1 302 Found",
            f"Location: {self.base_uri}/",
            "Content-Type: application/json",
        ]

    async def test_post_json(self) -> None:
        """A JSON body is sent as JSON, and says so in its content type."""
        client = self.create_client()

        response = await client.request("POST", f"{self.base_uri}/post", json={"foo": "bar"})

        body = dict(await response.to_array())

        assert "json" in _expect(body.pop("content-type"), str)
        assert body == {"foo": "bar", "REQUEST_METHOD": "POST"}

    async def test_post_array(self) -> None:
        """A mapping body is sent as a form, which the echo answers field by field."""
        client = self.create_client()

        response = await client.request("POST", f"{self.base_uri}/post", body={"foo": "bar"})

        assert await response.to_array() == {"foo": "bar", "REQUEST_METHOD": "POST"}

    async def test_post_resource(self) -> None:
        """A body read from somewhere else is sent as it is produced."""
        client = self.create_client()

        response = await client.request(
            "POST",
            f"{self.base_uri}/post",
            body=_parts(b"foo=0123456789"),
        )

        body = await response.to_array()

        assert body == {"foo": "0123456789", "REQUEST_METHOD": "POST"}

    async def test_post_callback(self) -> None:
        """A body produced in pieces, empty ones included, arrives as one form."""
        client = self.create_client()

        response = await client.request(
            "POST",
            f"{self.base_uri}/post",
            body=_parts(b"foo", b"", b"=", b"0123456789"),
        )

        assert await response.to_array() == {"foo": "0123456789", "REQUEST_METHOD": "POST"}

    async def test_cancel(self) -> None:
        """A cancelled transfer has nothing left to read."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/timeout-header")

        await response.cancel()

        with pytest.raises(TransportError):
            _ = await response.get_content()

    async def test_info_on_canceled_response(self) -> None:
        """Cancelling is something the transfer info records."""
        client = self.create_client()

        response = await client.request("GET", f"{self.base_uri}/timeout-header")

        assert _info(response, "canceled", bool) is False
        await response.cancel()
        assert _info(response, "canceled", bool) is True

    async def test_resolve(self) -> None:
        """A host pinned to an address is reached at it, for the request that pinned it only."""
        client = self.create_client()
        response = await client.request(
            "GET",
            f"http://{_PINNED_HOST}:{self.port}/",
            resolve={_PINNED_HOST: "127.0.0.1"},
        )

        assert response.get_status_code() == 200

        with pytest.raises(TransportError):
            _ = await client.request("GET", f"http://{_PINNED_HOST}:{self.port}/", timeout=1)

    async def test_idn_resolve(self) -> None:
        """A very long label and a non-ASCII name both resolve to what they are pinned to."""
        client = self.create_client()

        long_host = "0" + "-" * 61 + "0.com"
        response = await client.request(
            "GET",
            f"http://{long_host}:{self.port}/",
            resolve={long_host: "127.0.0.1"},
        )

        assert response.get_status_code() == 200

        response = await client.request(
            "GET",
            f"http://Bücher.example:{self.port}/",
            resolve={"xn--bcher-kva.example": "127.0.0.1"},
        )

        assert response.get_status_code() == 200

    async def test_ipv6_resolve(self) -> None:
        """A host pinned to an IPv6 address is reached over IPv6."""
        server = TestHttpServer(host=_IPV6_HOST)
        server.start()
        try:
            client = self.create_client()
            response = await client.request(
                "GET",
                f"http://{_PINNED_HOST}:{server.port}/",
                resolve={_PINNED_HOST: _IPV6_HOST},
            )

            assert response.get_status_code() == 200
        finally:
            server.stop()

    async def test_not_a_timeout(self) -> None:
        """The timeout is how long a transfer may go quiet for, not how long it may take."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/timeout-header", timeout=0.9)
        await asyncio.sleep(1)
        assert response.get_status_code() == 200

    async def test_timeout_on_access(self) -> None:
        """A head that does not arrive in time fails the request."""
        client = self.create_client()

        with pytest.raises(TransportError):
            _ = await client.request("GET", f"{self.base_uri}/timeout-header", timeout=0.1)

    async def test_timeout_is_not_a_fatal_error(self) -> None:
        """A transfer that timed out mid-body carries on being read."""
        await asyncio.sleep(0.3)  # let the previous test release the server
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/timeout-body", timeout=0.25)

        with pytest.raises(TransportTimeoutError):
            _ = await response.get_content()

        for _attempt in range(10):
            try:
                content = await response.get_content()
            except TransportTimeoutError:
                continue
            assert content == b"<1><2>"
            break
        else:
            pytest.fail("the body never arrived")

    async def test_timeout_with_active_concurrent_stream(self) -> None:
        """A transfer that keeps arriving does not hold a timeout back."""
        first = TestHttpServer()
        second = TestHttpServer()
        first.start()
        second.start()
        try:
            client = self.create_client()
            streaming = await client.request("GET", f"http://{_HOST}:{first.port}/max-duration")
            blocking = await client.request(
                "GET",
                f"http://{_HOST}:{second.port}/timeout-body",
                timeout=0.25,
            )

            assert streaming.get_status_code() == 200
            assert blocking.get_status_code() == 200

            with pytest.raises(TransportError):
                _ = await blocking.get_content()
        finally:
            first.stop()
            second.stop()

    async def test_timeout_on_initialize(self) -> None:
        """Four heads that never arrive time out alongside each other, not one after another."""
        first = TestHttpServer()
        second = TestHttpServer()
        first.start()
        second.start()
        try:
            client = self.create_client()
            start = time.monotonic()

            async with asyncio.TaskGroup() as requests:
                for port in (first.port, second.port, first.port, second.port):
                    # The current context is right: it is the test's own, never a unit of work,
                    # and the four requests end with the task group.
                    # ast-grep-ignore: task-without-context
                    _ = requests.create_task(self._expect_timeout(client, port))

            assert time.monotonic() - start < 1.0
        finally:
            first.stop()
            second.stop()

    async def test_timeout_on_destruct(self) -> None:
        """The same four, each reported where its request was made."""
        first = TestHttpServer()
        second = TestHttpServer()
        first.start()
        second.start()
        try:
            client = self.create_client()
            start = time.monotonic()

            for port in (first.port, second.port, first.port, second.port):
                with pytest.raises(TransportError):
                    _ = await client.request(
                        "GET",
                        f"http://{_HOST}:{port}/timeout-header",
                        timeout=0.25,
                    )

            assert time.monotonic() - start < 2.0
        finally:
            first.stop()
            second.stop()

    async def test_destruct(self) -> None:
        """Leaving the block frees a transfer rather than waiting for the rest of it."""
        client = self.create_client()

        start = time.monotonic()
        async with await client.request("GET", f"{self.base_uri}/timeout-long"):
            pass
        duration = time.monotonic() - start

        assert duration > 1
        assert duration < 4

    async def test_proxy(self) -> None:
        """The ``proxy`` option is asked for the absolute URL, with its own credentials."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/", proxy=self.base_uri)

        body = await response.to_array()
        assert body["HTTP_HOST"] == f"{_HOST}:{self.port}"
        assert self._is_proxied(body["REQUEST_URI"])

        response = await client.request(
            "GET",
            f"{self.base_uri}/",
            proxy=f"http://foo:b%3Dar@{_HOST}:{self.port}",
        )

        body = await response.to_array()
        assert body["HTTP_PROXY_AUTHORIZATION"] == "Basic Zm9vOmI9YXI="

        response = await client.request("GET", f"{self.base_uri}/301/proxy", proxy=self.base_uri)

        body = await response.to_array()
        assert body["HTTP_HOST"] == f"{_HOST}:{self.port}"
        assert self._is_proxied(body["REQUEST_URI"])

    async def test_no_proxy(self) -> None:
        """``http_proxy`` is obeyed with no option at all, and ``no_proxy`` exempts a host."""
        client = self.create_client()

        with pytest.MonkeyPatch.context() as environment:
            # An inherited no_proxy (common on dev machines and CI runners) would
            # exempt the local host before http_proxy is ever consulted.
            environment.delenv("no_proxy", raising=False)
            environment.delenv("NO_PROXY", raising=False)
            environment.setenv("http_proxy", self.base_uri)

            body = await (await client.request("GET", f"{self.base_uri}/")).to_array()
            assert self._is_proxied(body["REQUEST_URI"])

            environment.setenv("no_proxy", _HOST)

            body = await (await client.request("GET", f"{self.base_uri}/")).to_array()
            assert body["REQUEST_URI"] == "/"

    async def test_auto_encoding_request(self) -> None:
        """A client asks for a compressed body by itself, and hands it over decoded."""
        client = self.create_client()
        response = await client.request("GET", self.base_uri)

        assert response.get_status_code() == 200

        assert _header(response, "vary") == ["Accept-Encoding"]
        assert "gzip" in _header(response, "content-encoding")[0]

        body = await response.to_array()

        assert "gzip" in _expect(body["HTTP_ACCEPT_ENCODING"], str)

    async def test_base_uri(self) -> None:
        """A relative URL is resolved against the base, traversal included."""
        client = self.create_client()
        response = await client.request("GET", "../404", base_uri=f"{self.base_uri}/abc/")

        assert response.get_status_code() == 404
        assert _header(response, "content-type") == ["application/json"]

    async def test_query(self) -> None:
        """Query parameters are merged into the ones the URL already carried."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/?a=a", query={"b": "b"})

        body = await response.to_array()
        assert body["REQUEST_METHOD"] == "GET"
        assert body["REQUEST_URI"] == "/?a=a&b=b"

    async def test_informational_response(self) -> None:
        """A 1xx ahead of the real status is read past, not answered with."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/103")

        assert await response.get_content() == b"Here the body"
        assert response.get_status_code() == 200

    async def test_userland_encoding_request(self) -> None:
        """Asking for an encoding outright hands the body over as it arrived."""
        client = self.create_client()
        response = await client.request("GET", self.base_uri, headers={"Accept-Encoding": "gzip"})

        assert _header(response, "vary") == ["Accept-Encoding"]
        assert "gzip" in _header(response, "content-encoding")[0]

        content = await response.get_content()
        assert content[:1] == b"\x1f"

        body = _decode_object(gzip.decompress(content))
        assert body["HTTP_ACCEPT_ENCODING"] == "gzip"

    async def test_gzip_broken(self) -> None:
        """A body compressed only in name fails the transfer."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/gzip-broken")

        with pytest.raises(TransportError):
            _ = await response.get_content()

    async def test_max_duration(self) -> None:
        """A transfer outlasting its whole-request limit ends there, however much arrives."""
        client = self.create_client()
        response = await client.request("GET", f"{self.base_uri}/max-duration", max_duration=0.1)

        start = time.monotonic()

        with pytest.raises(TransportError):
            _ = await response.get_content()

        assert time.monotonic() - start < 10

    async def test_max_connect_duration(self) -> None:
        """Connecting is given its own limit, well short of the idle one."""
        client = self.create_client()

        start = time.monotonic()

        with pytest.raises(TransportError):
            _ = await client.request(
                "GET",
                "http://10.255.255.1/",
                max_connect_duration=0.1,
                timeout=10,
            )

        duration = time.monotonic() - start

        assert duration < 2, "should give up long before the 10s idle timeout"
        assert duration > 0.05, "should take at least some time before giving up"

    async def test_with_options(self) -> None:
        """Options become the defaults of a new client, and leave this one as it was."""
        client = self.create_client()
        scoped = client.with_options(base_uri=f"{self.base_uri}/")

        assert scoped is not client
        assert type(scoped) is type(client)

        response = await scoped.request("GET", "/")
        assert response.get_status_code() == 200

    async def test_send_request_prefers_the_request_headers(self) -> None:
        """A header the request carries is sent; one it lacks is filled from the options."""
        client = self.create_client()
        request = Request("GET", f"{self.base_uri}/", headers={"Foo": "from-request"})

        response = await client.send_request(
            request,
            headers={"Foo": "from-options", "Bar": "from-options"},
        )

        body = await response.to_array()
        assert body["HTTP_FOO"] == "from-request"
        assert body["HTTP_BAR"] == "from-options"

    async def test_send_request_resolves_a_relative_request_uri(self) -> None:
        """A request whose URI is relative is resolved against ``base_uri``."""
        client = self.create_client()

        response = await client.send_request(
            Request("GET", "../404"),
            base_uri=f"{self.base_uri}/abc/",
        )

        assert response.get_status_code() == 404

    async def test_send_request_merges_the_query_option(self) -> None:
        """``query`` is merged into the query the request's URI already carried."""
        client = self.create_client()

        response = await client.send_request(
            Request("GET", f"{self.base_uri}/?a=a"),
            query={"b": "b"},
        )

        body = await response.to_array()
        assert body["REQUEST_URI"] == "/?a=a&b=b"

    async def test_send_request_applies_auth_bearer_only_without_one(self) -> None:
        """``auth_bearer`` fills an Authorization the request has none of, and replaces none."""
        client = self.create_client()

        response = await client.send_request(
            Request("GET", f"{self.base_uri}/"),
            auth_bearer="from-the-option",
        )

        assert (await response.to_array())["HTTP_AUTHORIZATION"] == "Bearer from-the-option"

        response = await client.send_request(
            Request(
                "GET",
                f"{self.base_uri}/",
                headers={"Authorization": "Bearer from-the-request"},
            ),
            auth_bearer="from-the-option",
        )

        assert (await response.to_array())["HTTP_AUTHORIZATION"] == "Bearer from-the-request"

    async def test_send_request_refuses_a_body_on_both(self) -> None:
        """A request carrying a body plus a ``body`` option is a request refused, not merged."""
        client = self.create_client()
        request = Request("POST", f"{self.base_uri}/post", body=b"foo=bar")

        with pytest.raises(InvalidArgumentError, match=re.escape(_BOTH_BODIES)):
            _ = await client.send_request(request, body={"foo": "baz"})

    async def test_request_is_send_request_of_the_same_request(self) -> None:
        """``request(method, url)`` answers as ``send_request`` of that method and URL does."""
        client = self.create_client()

        direct = await (await client.request("GET", f"{self.base_uri}/")).to_array()
        sent = await (await client.send_request(Request("GET", f"{self.base_uri}/"))).to_array()

        assert _without_client_port(sent) == _without_client_port(direct)

    async def test_post_multipart(self, tmp_path: Path) -> None:
        """A form holding a file is sent as multipart, the file named and typed after itself."""
        client = self.create_client()
        photo = tmp_path / "photo.png"
        _ = photo.write_bytes(_PHOTO)

        with photo.open("rb") as file:
            response = await client.request(
                "POST",
                f"{self.base_uri}/multipart",
                body={"caption": "hello", "photo": file},
            )
            echo = await response.to_array()

        assert _expect(echo["content-type"], str).startswith("multipart/form-data; boundary=")
        assert echo["parts"] == [
            {"name": "caption", "filename": None, "content-type": None, "content": "hello"},
            {
                "name": "photo",
                "filename": "photo.png",
                "content-type": "image/png",
                "content": _PHOTO.decode("latin-1"),
            },
        ]

    async def test_post_multipart_with_an_unnamed_file(self) -> None:
        """A file with no name of its own goes as ``unknown``, of no type anyone can guess."""
        client = self.create_client()

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            body={"data": io.BytesIO(b"plain bytes")},
        )

        assert (await response.to_array())["parts"] == [
            {
                "name": "data",
                "filename": "unknown",
                "content-type": "application/octet-stream",
                "content": "plain bytes",
            },
        ]

    async def test_post_multipart_keeps_the_callers_boundary(self) -> None:
        """A multipart content type the caller set, boundary and all, is the one the body uses."""
        client = self.create_client()
        content_type = "multipart/form-data; boundary=xtr-boundary"

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            headers={"Content-Type": content_type},
            body={"caption": "hello", "data": io.BytesIO(b"plain bytes")},
        )

        echo = await response.to_array()
        assert echo["content-type"] == content_type
        parts = cast("Sequence[Mapping[str, object]]", _expect(echo["parts"], list))
        assert [part["name"] for part in parts] == ["caption", "data"]

    async def test_post_form_without_a_file_stays_url_encoded(self) -> None:
        """A form holding no file is sent url-encoded, not as multipart."""
        client = self.create_client()

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            body={"caption": "hello"},
        )

        echo = await response.to_array()
        assert _expect(echo["content-type"], str).startswith("application/x-www-form-urlencoded")
        assert echo["parts"] == []

    async def test_post_multipart_form_without_files_when_the_caller_names_a_boundary(
        self,
    ) -> None:
        """A form holding no file goes as multipart, of a known length, once a boundary is named.

        A server that reads nothing but multipart forms is asked with one: the caller's
        content type, boundary and all, is the one the body uses.
        """
        client = self.create_client()
        content_type = "multipart/form-data; boundary=xtr-boundary"

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            headers={"Content-Type": content_type},
            body={"url": "https://example.com", "landscape": True, "tags": ["a", "b"]},
        )

        echo = await response.to_array()
        assert echo["content-type"] == content_type
        assert _expect(echo["content-length"], str).isdigit()
        assert echo["parts"] == [
            _text_part("url", "https://example.com"),
            _text_part("landscape", "true"),
            _text_part("tags", "a"),
            _text_part("tags", "b"),
        ]

    async def test_post_multipart_file_from_a_path(self, tmp_path: Path) -> None:
        """A file named by its path is sent as a part, under the name it was given."""
        client = self.create_client()
        scan = tmp_path / "scan-0001.png"
        _ = scan.write_bytes(_PHOTO)

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            body={"caption": "hello", "photo": MultipartFile(scan, "photo.png")},
        )

        echo = await response.to_array()
        assert _expect(echo["content-type"], str).startswith("multipart/form-data; boundary=")
        assert echo["parts"] == [
            _text_part("caption", "hello"),
            _file_part("photo", "photo.png", "image/png", _PHOTO),
        ]

    async def test_post_multipart_file_from_bytes(self) -> None:
        """Bytes already in hand are sent as a file of their own."""
        client = self.create_client()

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            body={"notes": MultipartFile(b"line one\r\nline two", "notes.txt")},
        )

        assert (await response.to_array())["parts"] == [
            _file_part("notes", "notes.txt", "text/plain", b"line one\r\nline two"),
        ]

    async def test_post_multipart_file_from_an_async_iterable(self) -> None:
        """A file produced in pieces, empty ones included, arrives as one part."""
        client = self.create_client()

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            body={"log": MultipartFile(_parts(b"first ", b"", b"second"), "events.txt")},
        )

        assert (await response.to_array())["parts"] == [
            _file_part("log", "events.txt", "text/plain", b"first second"),
        ]

    async def test_post_multipart_file_types_itself_after_its_name(self) -> None:
        """An untyped file is typed after its name, else as bytes; a typed one keeps its type."""
        client = self.create_client()

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            body={
                "photo": MultipartFile(_PHOTO, "photo.png"),
                "blob": MultipartFile(b"\x00\x01", "blob"),
                "notes": MultipartFile(b"# notes", "notes.txt", "text/markdown"),
            },
        )

        assert (await response.to_array())["parts"] == [
            _file_part("photo", "photo.png", "image/png", _PHOTO),
            _file_part("blob", "blob", "application/octet-stream", b"\x00\x01"),
            _file_part("notes", "notes.txt", "text/markdown", b"# notes"),
        ]

    async def test_post_multipart_file_among_plain_fields(self) -> None:
        """Plain values beside a file are parts as in any multipart form, in the mapping's order."""
        client = self.create_client()

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            body={
                "photo": MultipartFile(_PHOTO, "photo.png"),
                "caption": "hello",
                "raw": b"bytes",
                "count": 3,
                "ratio": 1.5,
                "public": True,
                "draft": False,
                "note": None,
                "tags": ["new", "sale"],
            },
        )

        assert (await response.to_array())["parts"] == [
            _file_part("photo", "photo.png", "image/png", _PHOTO),
            _text_part("caption", "hello"),
            _text_part("raw", "bytes"),
            _text_part("count", "3"),
            _text_part("ratio", "1.5"),
            _text_part("public", "true"),
            _text_part("draft", "false"),
            _text_part("note", ""),
            _text_part("tags", "new"),
            _text_part("tags", "sale"),
        ]

    async def test_post_multipart_files_repeated_under_one_name(self, tmp_path: Path) -> None:
        """A list of files is one part per file, under the name they share, in the list's order.

        Every size is known — bytes and a path — so the body still declares its length.
        """
        client = self.create_client()
        scan = tmp_path / "scan-0001.png"
        _ = scan.write_bytes(_PHOTO)

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            body={
                "caption": "hello",
                "files": [
                    MultipartFile(b"second", "b.txt"),
                    MultipartFile(scan, "photo.png"),
                    MultipartFile(b"first", "a.txt"),
                ],
                "archives": (MultipartFile(b"PK", "pages.zip", "application/zip"),),
            },
        )

        echo = await response.to_array()
        assert _expect(echo["content-length"], str).isdigit()
        assert echo["transfer-encoding"] is None
        assert echo["parts"] == [
            _text_part("caption", "hello"),
            _file_part("files", "b.txt", "text/plain", b"second"),
            _file_part("files", "photo.png", "image/png", _PHOTO),
            _file_part("files", "a.txt", "text/plain", b"first"),
            _file_part("archives", "pages.zip", "application/zip", b"PK"),
        ]

    async def test_post_multipart_files_refuse_plain_values_beside_them(self) -> None:
        """A list holding a file beside a plain value is refused, by name, before anything is sent.

        The file ahead of the plain value comes from an async iterable, which is asked for its
        first piece only once the body is on its way out: left untouched, it shows nothing was
        sent.
        """
        client = self.create_client()
        started: list[bool] = []

        with pytest.raises(InvalidArgumentError, match='"files"'):
            _ = await client.request(
                "POST",
                f"{self.base_uri}/multipart",
                body={"files": [MultipartFile(_watched(started, b"first"), "a.txt"), "plain"]},
            )

        assert started == []

    async def test_post_multipart_file_keeps_the_callers_boundary(self) -> None:
        """A multipart content type the caller set, boundary and all, is the one the body uses."""
        client = self.create_client()
        content_type = "multipart/form-data; boundary=xtr-boundary"

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            headers={"Content-Type": content_type},
            body={"caption": "hello", "notes": MultipartFile(b"plain bytes", "notes.txt")},
        )

        echo = await response.to_array()
        assert echo["content-type"] == content_type
        assert echo["parts"] == [
            _text_part("caption", "hello"),
            _file_part("notes", "notes.txt", "text/plain", b"plain bytes"),
        ]

    async def test_post_multipart_file_refuses_a_missing_path_before_sending(
        self,
        tmp_path: Path,
    ) -> None:
        """A path naming no file is refused, by name, before any of the body is produced.

        The part ahead of it comes from an async iterable, which is asked for its first piece
        only once the body is on its way out: left untouched, it shows nothing was sent.
        """
        client = self.create_client()
        started: list[bool] = []
        missing = tmp_path / "absent-on-disk.pdf"

        with pytest.raises(InvalidArgumentError, match=re.escape(missing.name)):
            _ = await client.request(
                "POST",
                f"{self.base_uri}/multipart",
                body={
                    "log": MultipartFile(_watched(started, b"first"), "events.txt"),
                    "report": MultipartFile(missing, "report.pdf"),
                },
            )

        assert started == []

    async def test_post_multipart_file_of_known_size_declares_its_length(
        self,
        tmp_path: Path,
    ) -> None:
        """A body whose every part has a known size declares its length rather than chunking."""
        client = self.create_client()
        scan = tmp_path / "scan-0001.png"
        _ = scan.write_bytes(_PHOTO)

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            body={
                "caption": "hello",
                "photo": MultipartFile(scan, "photo.png"),
                "notes": MultipartFile(b"plain bytes", "notes.txt"),
            },
        )

        echo = await response.to_array()
        assert _expect(echo["content-length"], str).isdigit()
        assert echo["transfer-encoding"] is None
        assert echo["parts"] == [
            _text_part("caption", "hello"),
            _file_part("photo", "photo.png", "image/png", _PHOTO),
            _file_part("notes", "notes.txt", "text/plain", b"plain bytes"),
        ]

    async def test_post_multipart_file_from_an_async_iterable_is_sent_chunked(self) -> None:
        """A part whose size nobody knows has the body sent chunked, with no length declared."""
        client = self.create_client()

        response = await client.request(
            "POST",
            f"{self.base_uri}/multipart",
            body={
                "caption": "hello",
                "log": MultipartFile(_parts(b"first ", b"second"), "events.txt"),
            },
        )

        echo = await response.to_array()
        assert echo["transfer-encoding"] == "chunked"
        assert echo["content-length"] is None
        assert echo["parts"] == [
            _text_part("caption", "hello"),
            _file_part("log", "events.txt", "text/plain", b"first second"),
        ]

    async def test_redirect_307_resends_a_multipart_file_it_can_read_again(
        self,
        tmp_path: Path,
    ) -> None:
        """A 307 repeats the body, and a file named by its path is read again from the start."""
        client = self.create_client()
        scan = tmp_path / "scan-0001.png"
        _ = scan.write_bytes(_PHOTO)

        response = await client.request(
            "POST",
            f"{self.base_uri}/307/multipart",
            body={"photo": MultipartFile(scan, "photo.png")},
        )

        echo = await response.to_array()
        assert _info(response, "redirect_count", int) == 1
        assert echo["parts"] == [_file_part("photo", "photo.png", "image/png", _PHOTO)]

    async def test_redirect_307_refuses_to_resend_a_stream(self) -> None:
        """A 307 repeats the body, and one produced as it went is gone: following it fails.

        One file of a list produced as it goes is enough, whatever the others are.
        """
        client = self.create_client()

        with pytest.raises(TransportError):
            _ = await client.request(
                "POST",
                f"{self.base_uri}/307/multipart",
                body={"log": MultipartFile(_parts(b"first"), "events.txt")},
            )

        with pytest.raises(TransportError):
            _ = await client.request(
                "POST",
                f"{self.base_uri}/307/multipart",
                body={
                    "files": [
                        MultipartFile(b"kept", "a.txt"),
                        MultipartFile(_parts(b"first"), "events.txt"),
                    ]
                },
            )

        with pytest.raises(TransportError):
            _ = await client.request("POST", f"{self.base_uri}/307", body=_parts(b"foo=bar"))

    def _is_proxied(self, request_uri: object) -> bool:
        """Whether the server was asked for its own root in absolute form, as a proxy is."""
        proxied = rf"http://(localhost|127\.0\.0\.1):{self.port}/"
        return re.fullmatch(proxied, _expect(request_uri, str)) is not None

    @staticmethod
    async def _expect_timeout(client: HttpClientInterface, port: int) -> None:
        """Make a request whose head never arrives, and expect it to say so."""
        with pytest.raises(TransportError):
            _ = await client.request(
                "GET",
                f"http://{_HOST}:{port}/timeout-header",
                timeout=0.25,
            )
