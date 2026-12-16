from __future__ import annotations

from typing import Final

from xtr_http_kernel.data_collector import (
    LateDataCollectorInterface,
    ProfiledRequest,
    TracingDataCollectorInterface,
)
from xtr_http_message import ServerRequest

from xtr_gotenberg.data_collector import GotenbergDataCollector, TracedCall

_PROFILED: Final = ProfiledRequest(ServerRequest("GET", "/"), 200, {}, {})


def _made(size: int | None, duration_ms: float | None) -> TracedCall:
    return TracedCall(
        "MergePdfBuilder", "forms/pdf/merge", {}, (), status=200, size=size, duration_ms=duration_ms
    )


def _failed() -> TracedCall:
    return TracedCall(
        "MergePdfBuilder",
        "forms/pdf/merge",
        {},
        (),
        duration_ms=5.0,
        error={"class": "ClientError", "message": "no"},
    )


def test_it_is_the_gotenberg_panel() -> None:
    collector = GotenbergDataCollector()

    assert collector.name == "gotenberg"
    assert isinstance(collector, TracingDataCollectorInterface)
    assert isinstance(collector, LateDataCollectorInterface)


def test_outside_a_profiled_request_its_trace_keeps_nothing() -> None:
    collector = GotenbergDataCollector()

    collector.trace.record(_made(8, 1.0))

    assert collector.collect(_PROFILED)["calls"] == []


def test_it_counts_the_calls_their_failures_their_time_and_their_size() -> None:
    collector = GotenbergDataCollector()
    collector.begin_request()
    for call in (_made(8, 10.0), _made(None, 2.5), _failed()):
        collector.trace.record(call)

    data = collector.collect(_PROFILED)

    assert (data["count"], data["failed"], data["duration_ms"], data["size"]) == (3, 1, 17.5, 8)


def test_it_keeps_each_call_as_plain_data_in_the_order_made() -> None:
    collector = GotenbergDataCollector()
    collector.begin_request()
    calls = (_made(8, 1.0), _failed())
    for call in calls:
        collector.trace.record(call)

    data = collector.collect(_PROFILED)

    assert data["calls"] == [call.to_data() for call in calls]


def test_a_call_answered_after_the_response_started_is_kept_once_it_has_left() -> None:
    collector = GotenbergDataCollector()
    collector.begin_request()
    waiting = TracedCall("MergePdfBuilder", "forms/pdf/merge", {}, ())
    collector.trace.record(waiting)
    early = collector.collect(_PROFILED)

    waiting.status, waiting.duration_ms = 200, 4.0
    late = collector.late_collect(early, _PROFILED)

    assert (late["count"], late["duration_ms"]) == (1, 4.0)
    assert late["calls"] == [waiting.to_data()]
