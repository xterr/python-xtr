from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_http_client import MockHttpClient, MockResponse, TraceableHttpClient
from xtr_http_client_contracts import InvalidArgumentError, MultipartFile

from xtr_gotenberg.builder import Payload
from xtr_gotenberg.client import GotenbergClient, GotenbergClientInterface
from xtr_gotenberg.exception import ClientError, GotenbergRuntimeError
from xtr_gotenberg.value_object import HealthStatus, Version

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_client_contracts import RequestOptions

pytestmark = pytest.mark.anyio

_BASE_URI: Final = "http://gotenberg:3000/pdf/"
_MERGE: Final = "forms/pdf/merge"
_BOUNDARY: Final = re.compile(r"multipart/form-data; boundary=[0-9a-f]{32}")
_PAYLOAD: Final = Payload(
    {"metadata": '{"Author":"Ada"}', "files": (MultipartFile(b"%PDF-1.7", "a.pdf"),)},
    {"Gotenberg-Trace": "trace-1", "Gotenberg-Output-Filename": "merged"},
)
_UP: Final = b'{"status":"up","details":{"chromium":{"status":"up","timestamp":"t"}}}'
_DOWN: Final = (
    b'{"status":"down","details":{"chromium":{"status":"down","timestamp":"t",'
    b'"error":"Chromium is unhealthy"}}}'
)


def _client(*answers: MockResponse) -> GotenbergClient:
    return GotenbergClient(MockHttpClient(list(answers), base_uri=_BASE_URI))


async def _called(answer: MockResponse, payload: Payload = _PAYLOAD) -> Mapping[str, object]:
    """Call through a client answering with ``answer``, and return the options it was sent."""
    _ = await _client(answer).call(_MERGE, payload)
    return answer.get_request_options()


def _headers(options: Mapping[str, object]) -> Mapping[str, str]:
    return cast("Mapping[str, str]", options["headers"])


def test_it_is_a_gotenberg_client() -> None:
    assert isinstance(GotenbergClient(MockHttpClient()), GotenbergClientInterface)


def test_nothing_is_requested_when_it_is_made() -> None:
    http_client = MockHttpClient()

    _ = GotenbergClient(http_client)

    assert http_client.get_requests_count() == 0


async def test_a_call_posts_to_the_route_under_the_base_uri() -> None:
    answer = MockResponse(b"%PDF")

    _ = await _client(answer).call(_MERGE, _PAYLOAD)

    assert (answer.get_request_method(), answer.get_request_url()) == (
        "POST",
        "http://gotenberg:3000/pdf/forms/pdf/merge",
    )


async def test_a_call_sends_the_form_of_the_payload_as_it_is() -> None:
    options = await _called(MockResponse(b"%PDF"))

    assert options["body"] is _PAYLOAD.body


async def test_a_call_sends_the_headers_of_the_payload() -> None:
    headers = _headers(await _called(MockResponse(b"%PDF")))

    assert {name: headers[name] for name in _PAYLOAD.headers} == _PAYLOAD.headers


async def test_a_call_asks_for_a_multipart_form_with_a_boundary_of_its_own() -> None:
    headers = _headers(await _called(MockResponse(b"%PDF")))

    assert _BOUNDARY.fullmatch(headers["Content-Type"]) is not None


async def test_a_form_without_a_file_is_asked_for_as_multipart_too() -> None:
    headers = _headers(await _called(MockResponse(b"%PDF"), Payload({"url": "https://a.b"}, {})))

    assert _BOUNDARY.fullmatch(headers["Content-Type"]) is not None


async def test_each_call_picks_a_boundary_of_its_own() -> None:
    first, second = MockResponse(b"%PDF"), MockResponse(b"%PDF")
    client = _client(first, second)

    _ = await client.call(_MERGE, _PAYLOAD)
    _ = await client.call(_MERGE, _PAYLOAD)

    assert (
        _headers(first.get_request_options())["Content-Type"]
        != _headers(second.get_request_options())["Content-Type"]
    )


async def test_a_call_asks_for_an_answer_read_once_and_kept_nowhere() -> None:
    assert (await _called(MockResponse(b"%PDF")))["buffer"] is False


async def test_a_call_keeps_both_bodies_out_of_traces() -> None:
    extra = cast("Mapping[str, object]", (await _called(MockResponse(b"%PDF")))["extra"])

    assert extra["trace_content"] is False


async def test_a_call_keeps_the_urls_and_extra_headers_of_a_webhook_masked_in_traces() -> None:
    traced = TraceableHttpClient(MockHttpClient(MockResponse(b"", {"http_code": 204})))
    payload = Payload(
        {"files": (MultipartFile(b"%PDF-1.7", "a.pdf"),)},
        {
            "Gotenberg-Webhook-Url": "https://user:planted@hooks.test/done",
            "Gotenberg-Webhook-Events-Url": "https://user:planted@hooks.test/events",
            "Gotenberg-Webhook-Extra-Http-Headers": '{"Authorization":"planted"}',
        },
    )

    _ = await GotenbergClient(traced.with_options(base_uri=_BASE_URI)).call(_MERGE, payload)

    headers = traced.get_traced_requests()[0]["options"].get("headers", {})
    assert [headers.get(name) for name in payload.headers] == ["***", "***", "***"]


@pytest.mark.parametrize("status", [200, 204])
async def test_a_successful_answer_is_handed_back_unread(status: int) -> None:
    answer = MockResponse(b"%PDF-1.7", {"http_code": status})

    response = await _client(answer).call(_MERGE, _PAYLOAD)

    # A body that is not kept can be read whole only while none of it has been read.
    assert (response, await response.get_content()) == (answer, b"%PDF-1.7")


@pytest.mark.parametrize("status", [302, 400, 404, 413, 500, 503])
async def test_an_answer_outside_2xx_is_a_client_error_naming_its_status(status: int) -> None:
    answer = MockResponse(b"refused", {"http_code": status})

    with pytest.raises(ClientError, match=f"HTTP {status}"):
        _ = await _client(answer).call(_MERGE, _PAYLOAD)


async def test_a_client_error_carries_what_gotenberg_said() -> None:
    said = "Invalid form data: form field 'ranges' is invalid (got '1,2-3', want a JSON array)"
    answer = MockResponse(
        said, {"http_code": 400, "response_headers": {"Content-Type": "text/plain"}}
    )

    with pytest.raises(ClientError, match=re.escape(said)):
        _ = await _client(answer).call(_MERGE, _PAYLOAD)


async def test_a_client_error_quotes_a_url_gotenberg_said_without_its_credential() -> None:
    said = "Unable to download file from 'http://dl:planted@files.test/x.pdf': no such host"
    answer = MockResponse(said, {"http_code": 400})

    with pytest.raises(ClientError) as raised:
        _ = await _client(answer).call(_MERGE, _PAYLOAD)

    assert "planted" not in str(raised.value)
    assert "'http://dl:******@files.test/x.pdf'" in str(raised.value)


async def test_a_client_error_reads_a_message_arriving_in_pieces() -> None:
    answer = MockResponse(
        [b"The request body ", b"exceeds the ", b"configured size limit."], {"http_code": 413}
    )

    with pytest.raises(ClientError, match=r"The request body exceeds the configured size limit\."):
        _ = await _client(answer).call(_MERGE, _PAYLOAD)


async def test_a_client_error_reads_no_more_than_4096_bytes_of_the_message() -> None:
    answer = MockResponse([b"7" * 3000, b"7" * 3000], {"http_code": 400})

    with pytest.raises(ClientError) as raised:
        _ = await _client(answer).call(_MERGE, _PAYLOAD)

    assert str(raised.value).count("7") == 4096


async def test_a_client_error_without_a_message_still_names_the_route() -> None:
    with pytest.raises(ClientError, match=re.escape(f'"{_MERGE}"')):
        _ = await _client(MockResponse(b"", {"http_code": 503})).call(_MERGE, _PAYLOAD)


async def test_an_answer_refused_is_closed() -> None:
    answer = MockResponse([b"refused", b" twice"], {"http_code": 400})

    with pytest.raises(ClientError):
        _ = await _client(answer).call(_MERGE, _PAYLOAD)

    assert not answer.get_body().is_readable()


async def test_a_client_without_a_base_uri_is_a_runtime_error_naming_the_setting() -> None:
    client = GotenbergClient(MockHttpClient(base_uri=None))

    with pytest.raises(GotenbergRuntimeError, match="GOTENBERG_DSN") as raised:
        _ = await client.call(_MERGE, _PAYLOAD)

    assert not isinstance(raised.value, ClientError)


async def test_a_refusal_naming_something_other_than_the_route_is_passed_on() -> None:
    def refuse(_method: str, _url: str, _options: RequestOptions) -> MockResponse:
        raise InvalidArgumentError('The file "missing.pdf" names no file to read.')

    client = GotenbergClient(MockHttpClient(refuse, base_uri=_BASE_URI))

    with pytest.raises(InvalidArgumentError, match=r"missing\.pdf"):
        _ = await client.call(_MERGE, _PAYLOAD)


async def test_the_version_is_got_from_the_version_route() -> None:
    answer = MockResponse(b"9.14.0")

    _ = await _client(answer).version()

    assert (answer.get_request_method(), answer.get_request_url()) == (
        "GET",
        "http://gotenberg:3000/pdf/version",
    )


async def test_the_version_is_read_from_the_text_gotenberg_answers_with() -> None:
    assert await _client(MockResponse(b"9.14.0\n")).version() == Version(9, 14, 0)


async def test_a_version_route_answering_an_error_is_a_client_error() -> None:
    with pytest.raises(ClientError, match="HTTP 404"):
        _ = await _client(MockResponse(b"404 page not found", {"http_code": 404})).version()


async def test_the_version_without_a_base_uri_is_a_runtime_error_naming_the_setting() -> None:
    with pytest.raises(GotenbergRuntimeError, match="GOTENBERG_DSN"):
        _ = await GotenbergClient(MockHttpClient(base_uri=None)).version()


async def test_the_health_is_got_from_the_health_route() -> None:
    answer = MockResponse(_UP)

    _ = await _client(answer).health()

    assert (answer.get_request_method(), answer.get_request_url()) == (
        "GET",
        "http://gotenberg:3000/pdf/health",
    )


async def test_a_server_answering_its_health_with_200_is_up() -> None:
    health = await _client(MockResponse(_UP)).health()

    assert health == HealthStatus(up=True, details={"chromium": {"status": "up", "timestamp": "t"}})


async def test_a_server_answering_its_health_with_503_is_down_not_an_error() -> None:
    health = await _client(MockResponse(_DOWN, {"http_code": 503})).health()

    assert health == HealthStatus(
        up=False,
        details={
            "chromium": {"status": "down", "timestamp": "t", "error": "Chromium is unhealthy"}
        },
    )


async def test_a_health_route_answering_another_error_is_a_client_error() -> None:
    with pytest.raises(ClientError, match="HTTP 401"):
        _ = await _client(MockResponse(b"Unauthorized", {"http_code": 401})).health()


async def test_the_health_without_a_base_uri_is_a_runtime_error_naming_the_setting() -> None:
    with pytest.raises(GotenbergRuntimeError, match="GOTENBERG_DSN"):
        _ = await GotenbergClient(MockHttpClient(base_uri=None)).health()
