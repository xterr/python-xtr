from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

import pytest
from xtr_clock import MockClock
from xtr_http_client_contracts import MultipartFile
from xtr_http_kernel.data_collector import RequestTrace, clone_var
from xtr_stopwatch import ROOT, Stopwatch

from tests.support.recording_client import RecordingClient
from tests.support.streamed_response import streamed
from xtr_gotenberg.builder import Payload
from xtr_gotenberg.client import GotenbergClientInterface
from xtr_gotenberg.data_collector import TraceableGotenbergClient, TracedCall
from xtr_gotenberg.data_collector._masking import MASK
from xtr_gotenberg.exception import ClientError

if TYPE_CHECKING:
    from xtr_http_client_contracts import HttpResponseInterface

    from xtr_gotenberg.value_object.health_status import HealthStatus
    from xtr_gotenberg.value_object.version import Version

pytestmark = pytest.mark.anyio

_HTML: Final = "forms/chromium/convert/html"
_SECONDS: Final = 0.25
_FILE_HEADERS: Final = {
    "Content-Type": "application/pdf",
    "Content-Length": "8",
    "Content-Disposition": (
        "attachment; filename=\"r_sum_.pdf\"; filename*=UTF-8''r%C3%A9sum%C3%A9.pdf"
    ),
    "Gotenberg-Version": "9.14.0",
}


@final
class _Answering(GotenbergClientInterface):
    """Takes a quarter of a second on ``clock`` to answer every call with ``outcome``."""

    def __init__(self, clock: MockClock, outcome: HttpResponseInterface | Exception) -> None:
        self._clock = clock
        self._outcome = outcome

    @override
    async def call(self, endpoint: str, payload: Payload) -> HttpResponseInterface:
        self._clock.sleep(_SECONDS)
        if isinstance(self._outcome, Exception):
            raise self._outcome
        return self._outcome

    @override
    async def health(self) -> HealthStatus:
        raise NotImplementedError

    @override
    async def version(self) -> Version:
        raise NotImplementedError


def _payload() -> Payload:
    return Payload.create(
        [("files", MultipartFile(b"<h1>planted</h1>", "index.html")), ("userPassword", "planted")],
        [("Gotenberg-Output-Filename", "invoice")],
    )


def _recording() -> RequestTrace[TracedCall]:
    trace: RequestTrace[TracedCall] = RequestTrace("gotenberg_calls_test")
    trace.begin()
    return trace


def _traced(
    outcome: HttpResponseInterface | Exception, trace: RequestTrace[TracedCall]
) -> TraceableGotenbergClient:
    """Trace a client answering with ``outcome``, timed on a clock of its own."""
    clock = MockClock()
    return TraceableGotenbergClient(_Answering(clock, outcome), trace, clock=clock)


async def _only_call(
    traced: TraceableGotenbergClient, trace: RequestTrace[TracedCall]
) -> TracedCall:
    _ = await traced.call(_HTML, _payload())
    (call,) = trace.entries()
    return call


async def test_outside_a_profiled_request_the_call_is_passed_on_and_nothing_is_kept() -> None:
    inner = RecordingClient()
    trace: RequestTrace[TracedCall] = RequestTrace("gotenberg_calls_test")

    answer = await TraceableGotenbergClient(inner, trace).call(_HTML, _payload())

    assert answer is inner.response
    assert len(inner.calls) == 1
    assert trace.entries() == ()


async def test_the_call_is_kept_with_its_builder_route_fields_and_headers() -> None:
    trace = _recording()

    call = await _only_call(_traced(streamed(headers=_FILE_HEADERS), trace), trace)

    assert (call.builder, call.endpoint) == ("HtmlPdfBuilder", _HTML)
    assert call.fields == clone_var({"files": ["index.html"], "userPassword": MASK})
    assert call.headers == ("Gotenberg-Output-Filename: invoice",)


async def test_nothing_sent_is_kept_unmasked() -> None:
    trace = _recording()

    call = await _only_call(_traced(streamed(headers=_FILE_HEADERS), trace), trace)

    assert "planted" not in repr(call.to_data())


async def test_the_status_name_type_size_and_version_of_the_answer_are_kept() -> None:
    trace = _recording()

    call = await _only_call(_traced(streamed(headers=_FILE_HEADERS), trace), trace)

    assert (call.status, call.file_name, call.content_type) == (
        200,
        "résumé.pdf",
        "application/pdf",
    )
    assert (call.size, call.gotenberg_version) == (8, "9.14.0")


async def test_an_answer_naming_no_file_and_no_length_keeps_neither() -> None:
    trace = _recording()
    # Streamed a piece at a time, as Gotenberg answers a read route: no length is announced.
    chunked = streamed([b'{"a.pdf"', b": {}}"])

    call = await _only_call(_traced(chunked, trace), trace)

    assert (call.file_name, call.size, call.content_type, call.gotenberg_version) == (
        None,
        None,
        None,
        None,
    )


async def test_the_answer_is_handed_back_unread() -> None:
    trace = _recording()
    answer = streamed(headers=_FILE_HEADERS)

    handed = await _traced(answer, trace).call(_HTML, _payload())

    assert handed is answer
    assert await answer.get_content() == b"%PDF-1.7"


async def test_without_a_stopwatch_the_call_is_timed_on_the_clock() -> None:
    trace = _recording()

    call = await _only_call(_traced(streamed(headers=_FILE_HEADERS), trace), trace)

    assert call.duration_ms == _SECONDS * 1000


async def test_with_a_section_open_the_call_is_timed_on_the_stopwatch() -> None:
    trace = _recording()
    timed = MockClock()
    stopwatch = Stopwatch(timed)
    stopwatch.open_section()
    traced = TraceableGotenbergClient(
        _Answering(timed, streamed(headers=_FILE_HEADERS)), trace, stopwatch, MockClock()
    )

    call = await _only_call(traced, trace)

    event = stopwatch.get_event("HtmlPdfBuilder #1")
    assert (event.category, event.get_duration()) == ("gotenberg.generate", _SECONDS * 1000)
    assert call.duration_ms == _SECONDS * 1000


async def test_each_call_of_a_request_is_an_event_of_its_own() -> None:
    trace = _recording()
    stopwatch = Stopwatch(MockClock())
    stopwatch.open_section()
    clock = MockClock()
    traced = TraceableGotenbergClient(
        _Answering(clock, streamed(headers=_FILE_HEADERS)), trace, stopwatch, clock
    )

    _ = await traced.call(_HTML, _payload())
    _ = await traced.call("forms/pdf/merge", _payload())

    assert [
        stopwatch.get_event(name).category for name in ("HtmlPdfBuilder #1", "MergePdfBuilder #2")
    ] == ["gotenberg.generate", "gotenberg.generate"]


async def test_with_no_section_open_the_stopwatch_is_left_alone() -> None:
    trace = _recording()
    stopwatch = Stopwatch(MockClock())
    clock = MockClock()
    traced = TraceableGotenbergClient(
        _Answering(clock, streamed(headers=_FILE_HEADERS)), trace, stopwatch, clock
    )

    call = await _only_call(traced, trace)

    assert stopwatch.get_sections()[ROOT].get_events() == {}
    assert call.duration_ms == _SECONDS * 1000


async def test_a_route_no_builder_sends_to_keeps_no_builder() -> None:
    trace = _recording()
    traced = _traced(streamed(headers=_FILE_HEADERS), trace)

    _ = await traced.call("forms/elsewhere", _payload())

    assert [call.builder for call in trace.entries()] == [None]


async def test_a_failed_call_is_kept_with_its_error_and_raised_on() -> None:
    trace = _recording()
    refused = ClientError('Gotenberg answered "forms/chromium/convert/html" with HTTP 400: no')

    with pytest.raises(ClientError) as raised:
        _ = await _traced(refused, trace).call(_HTML, _payload())

    (call,) = trace.entries()
    assert raised.value is refused
    assert call.error == {
        "class": "xtr_gotenberg.exception.client_error.ClientError",
        "message": str(refused),
    }
    assert (call.status, call.duration_ms) == (None, _SECONDS * 1000)


async def test_a_failed_call_keeps_a_url_its_error_quotes_without_its_credential() -> None:
    trace = _recording()
    broken = OSError("All connection attempts failed for 'http://dl:planted@files.test/x.pdf'")

    with pytest.raises(OSError, match="planted"):
        _ = await _traced(broken, trace).call(_HTML, _payload())

    (call,) = trace.entries()
    assert call.error is not None
    assert call.error["message"] == (
        f"All connection attempts failed for 'http://dl:{MASK}@files.test/x.pdf'"
    )


async def test_health_and_version_are_asked_of_the_client_and_never_kept() -> None:
    trace = _recording()
    inner = RecordingClient()
    traced = TraceableGotenbergClient(inner, trace)

    health, version = await traced.health(), await traced.version()

    assert (health, version) == (inner.health_status, inner.server_version)
    assert trace.entries() == ()
