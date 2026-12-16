from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_http_client_contracts import MultipartFile
from xtr_http_message import Request

from tests.support.fake_client import FakeClient
from tests.support.fake_stream import FakeStream
from xtr_http_client import MockHttpClient, MockResponse, TraceableHttpClient
from xtr_http_client.exception import ClientError, TransportError

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from pathlib import Path

    from xtr_http_client import TracedRequest

pytestmark = pytest.mark.anyio

_URL = "https://example.com/foo/bar"


async def _watched(started: list[bool]) -> AsyncIterator[bytes]:
    started.append(True)
    yield b"piece"


async def test_a_request_is_written_down_as_it_was_made() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"hello")))

    async with await client.request("GET", _URL, headers={"X-Kind": "thing"}) as response:
        assert await response.get_content() == b"hello"

    traced = client.get_traced_requests()

    assert len(traced) == 1
    assert traced[0]["method"] == "GET"
    assert traced[0]["url"] == _URL
    assert traced[0]["options"] == {"headers": {"X-Kind": "thing"}}
    assert traced[0]["content"] == b"hello"


async def test_traces_are_bounded_and_mask_credentials() -> None:
    def answer(method: str, url: str, options: object) -> MockResponse:
        del method, url, options
        return MockResponse(b"")

    client = TraceableHttpClient(MockHttpClient(answer))

    for number in range(TraceableHttpClient.MAX_TRACES + 1):
        async with await client.request(
            "GET",
            f"{_URL}?n={number}",
            auth_basic=("user", "pa55"),
            headers={
                "Proxy-Authorization": "Basic cHJveHk=",
                "Cookie": "sid=1",
                "X-Kind": "thing",
            },
        ):
            pass

    traced = client.get_traced_requests()

    assert len(traced) == TraceableHttpClient.MAX_TRACES
    assert traced[0]["url"] == f"{_URL}?n=1"
    assert traced[0]["options"] == {
        "auth_basic": "***",
        "headers": {"Proxy-Authorization": "***", "Cookie": "***", "X-Kind": "thing"},
    }


async def test_a_bearer_token_and_an_authorization_header_are_masked() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"")))

    async with await client.request(
        "GET", _URL, auth_bearer="t0ken", headers={"authorization": "Bearer t0ken"}
    ):
        pass

    assert client.get_traced_requests()[0]["options"] == {
        "auth_bearer": "***",
        "headers": {"authorization": "***"},
    }


async def test_the_headers_a_request_names_are_masked() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"")))
    extra = {"trace_masked_headers": ("x-hook-headers",)}

    async with await client.request(
        "POST",
        _URL,
        headers={"X-Hook-Headers": '{"Authorization": "s3cret"}', "X-Kind": "thing"},
        extra=extra,
    ):
        pass

    assert client.get_traced_requests()[0]["options"] == {
        "headers": {"X-Hook-Headers": "***", "X-Kind": "thing"},
        "extra": extra,
    }


async def test_a_sent_request_is_written_down_by_its_method_and_uri() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"sent")))

    async with await client.send_request(Request("POST", _URL)) as response:
        assert await response.get_content() == b"sent"

    traced = client.get_traced_requests()

    assert len(traced) == 1
    assert traced[0]["method"] == "POST"
    assert traced[0]["url"] == _URL
    assert traced[0]["content"] == b"sent"


async def test_what_the_transfer_knows_about_itself_is_written_down() -> None:
    client = TraceableHttpClient(MockHttpClient())

    async with await client.request("GET", _URL):
        pass

    info = client.get_traced_requests()[0]["info"]

    assert info["http_method"] == "GET"
    assert info["url"] == _URL
    assert info["http_code"] == 200


async def test_a_body_nobody_read_is_written_down_as_unread() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"hello")))

    async with await client.request("GET", _URL):
        pass

    assert client.get_traced_requests()[0]["content"] is None


async def test_a_body_read_as_json_is_written_down_as_the_bytes_it_was() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b'{"id": 7}')))

    async with await client.request("GET", _URL) as response:
        assert await response.to_array() == {"id": 7}

    assert client.get_traced_requests()[0]["content"] == b'{"id": 7}'


async def test_a_body_read_as_json_is_still_checked_for_its_status_first() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"Errored.", {"http_code": 400})))

    async with await client.request("GET", _URL) as response:
        with pytest.raises(ClientError):
            _ = await response.to_array()

    assert client.get_traced_requests()[0]["content"] is None


async def test_the_bodies_are_left_out_when_a_request_asks_for_that() -> None:
    client = TraceableHttpClient(MockHttpClient([MockResponse(b"hello"), MockResponse()]))

    async with await client.request(
        "POST",
        _URL,
        body=b"sent",
        extra={"trace_content": False},
    ) as response:
        assert await response.get_content() == b"hello"
    async with await client.request("POST", _URL, json={"id": 7}, extra={"trace_content": False}):
        pass

    traced = client.get_traced_requests()

    assert traced[0]["options"] == {"extra": {"trace_content": False}}
    assert traced[0]["content"] is False
    assert traced[1]["options"] == {"extra": {"trace_content": False}}
    assert traced[1]["content"] is False


async def test_a_form_of_multipart_files_is_written_down_as_given_and_never_read(
    tmp_path: Path,
) -> None:
    started: list[bool] = []
    body = {
        "log": MultipartFile(_watched(started), "log.txt"),
        "scan": MultipartFile(tmp_path / "never-opened.pdf", "scan.pdf"),
    }
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"")))

    async with await client.request("POST", _URL, body=body, auth_bearer="t0ken"):
        pass

    assert client.get_traced_requests()[0]["options"].get("body") is body
    assert started == []


async def test_an_extra_that_says_nothing_about_the_bodies_keeps_them() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"hello")))

    async with await client.request("GET", _URL, extra={"other": True}) as response:
        assert await response.get_content() == b"hello"

    assert client.get_traced_requests()[0]["content"] == b"hello"


async def test_a_body_not_kept_is_read_by_the_caller_alone() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b'{"id": 7}')))

    async with await client.request("GET", _URL, buffer=False) as response:
        assert await response.to_array() == {"id": 7}


async def test_a_body_not_kept_is_left_out_of_the_record_and_what_was_sent_is_not() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"hello")))

    async with await client.request("POST", _URL, body=b"sent", buffer=False) as response:
        assert await response.get_content() == b"hello"

    [traced] = client.get_traced_requests()
    assert traced["options"] == {"body": b"sent", "buffer": False}
    assert traced["info"]["http_code"] == 200
    assert traced["content"] is None


async def test_a_body_the_wrapped_client_does_not_keep_is_read_by_the_caller_alone() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b'{"id": 7}'))).with_options(
        buffer=False
    )

    async with await client.request("GET", _URL) as response:
        assert await response.to_array() == {"id": 7}

    assert client.get_traced_requests()[0]["content"] is None


async def test_a_request_that_brought_back_nothing_is_written_down_with_why() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(info={"error": "Refused."})))

    with pytest.raises(TransportError, match="Refused"):
        _ = await client.request("GET", _URL)

    traced = client.get_traced_requests()

    assert traced[0]["info"] == {"error": "Refused."}
    assert traced[0]["content"] is None


async def test_a_request_made_while_tracing_is_off_is_only_passed_on() -> None:
    switched_off = True
    client = TraceableHttpClient(
        MockHttpClient([MockResponse(b"first"), MockResponse(b"second")]),
        lambda: switched_off,
    )

    async with await client.request("GET", _URL) as response:
        assert await response.get_content() == b"first"

    assert client.get_traced_requests() == []

    switched_off = False
    async with await client.send_request(Request("GET", _URL)) as response:
        assert await response.get_content() == b"second"

    assert len(client.get_traced_requests()) == 1


async def test_a_sent_request_made_while_tracing_is_off_is_only_passed_on() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"sent")), lambda: True)

    async with await client.send_request(Request("GET", _URL)) as response:
        assert await response.get_content() == b"sent"

    assert client.get_traced_requests() == []


async def test_the_record_handed_over_is_not_the_one_the_client_appends_to() -> None:
    client = TraceableHttpClient(MockHttpClient())

    async with await client.request("GET", _URL):
        pass

    taken = client.get_traced_requests()
    taken.clear()

    assert len(client.get_traced_requests()) == 1


async def test_a_narrowed_client_writes_into_the_same_record() -> None:
    client = TraceableHttpClient(MockHttpClient([MockResponse(), MockResponse()]))

    narrowed = client.with_options(base_uri="https://example.org")
    async with await narrowed.request("GET", "/orders"):
        pass
    async with await client.request("GET", _URL):
        pass

    traced = client.get_traced_requests()

    assert narrowed is not client
    assert narrowed.get_traced_requests() == traced
    assert len(traced) == 2
    assert traced[0]["info"]["url"] == "https://example.org/orders"


async def test_resetting_forgets_every_request_written_down() -> None:
    client = TraceableHttpClient(MockHttpClient())

    async with await client.request("GET", _URL):
        pass
    await client.reset()

    assert client.get_traced_requests() == []


async def test_the_recorder_is_handed_the_live_record_as_it_is_written() -> None:
    handed: list[TracedRequest] = []
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"hello")), recorder=handed.append)

    async with await client.request("GET", _URL) as response:
        assert handed[0]["info"]["http_code"] == 200
        assert handed[0]["content"] is None
        _ = await response.get_content()

    assert handed == client.get_traced_requests()
    assert handed[0]["content"] == b"hello"


async def test_a_narrowed_client_hands_its_records_to_the_recorder_too() -> None:
    handed: list[TracedRequest] = []
    client = TraceableHttpClient(MockHttpClient(), recorder=handed.append)
    narrowed = client.with_options(headers={"X-Kind": "thing"})

    async with await narrowed.request("GET", _URL):
        pass

    assert [trace["url"] for trace in handed] == [_URL]


async def test_a_request_nobody_is_recording_is_not_handed_to_the_recorder() -> None:
    handed: list[TracedRequest] = []
    client = TraceableHttpClient(MockHttpClient(), lambda: True, handed.append)

    async with await client.request("GET", _URL):
        pass

    assert handed == []


async def test_resetting_leaves_records_already_handed_to_the_recorder() -> None:
    handed: list[TracedRequest] = []
    client = TraceableHttpClient(MockHttpClient(), recorder=handed.append)

    async with await client.request("GET", _URL):
        pass
    await client.reset()

    assert len(handed) == 1


async def test_resetting_forgets_what_a_narrowed_client_wrote_down_too() -> None:
    client = TraceableHttpClient(MockHttpClient())
    narrowed = client.with_options(headers={"X-Kind": "thing"})

    async with await narrowed.request("GET", _URL):
        pass
    await client.reset()

    assert narrowed.get_traced_requests() == []


async def test_resetting_reaches_a_wrapped_client_that_can_be_reset() -> None:
    inner = MockHttpClient()
    client = TraceableHttpClient(inner)

    async with await client.request("GET", _URL):
        pass
    await client.reset()

    assert inner.get_requests_count() == 0


async def test_resetting_leaves_a_wrapped_client_that_cannot_be_reset_alone() -> None:
    client = TraceableHttpClient(FakeClient())

    async with await client.request("GET", _URL):
        pass
    await client.reset()

    assert client.get_traced_requests() == []


async def test_the_response_handed_back_reads_as_the_wrapped_one_does() -> None:
    inner = MockResponse(b"payload", {"response_headers": {"X-Kind": "thing"}})
    client = TraceableHttpClient(MockHttpClient(inner))

    async with await client.request("GET", _URL) as response:
        assert response.get_status_code() == 200
        assert response.get_reason_phrase() == "OK"
        assert response.get_protocol_version() == "1.1"
        assert response.has_header("x-kind")
        assert list(response.get_header("x-kind")) == ["thing"]
        assert response.get_header_line("x-kind") == "thing"
        assert "X-Kind" in response.get_headers()
        assert response.get_info("http_code") == 200
        assert response.get_body() is inner.get_body()


async def test_a_copy_of_the_response_writes_into_the_record_as_well() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"payload")))

    async with await client.request("GET", _URL) as response:
        copies = (
            response.with_status(500),
            response.with_protocol_version("2"),
            response.with_header("X-Kind", "thing"),
            response.with_added_header("X-Kind", "other"),
            response.without_header("X-Kind"),
            response.with_body(FakeStream(b"replaced")),
        )

        for copy in copies:
            assert copy is not response
        assert await copies[2].get_content() == b"payload"

    assert client.get_traced_requests()[0]["content"] == b"payload"


async def test_cancelling_cancels_the_wrapped_transfer() -> None:
    client = TraceableHttpClient(MockHttpClient(MockResponse(b"payload")))

    response = await client.request("GET", _URL)
    await response.cancel()

    assert response.get_info("canceled") is True
