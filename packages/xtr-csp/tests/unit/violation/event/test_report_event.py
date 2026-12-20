from __future__ import annotations

import pytest
from xtr_event_dispatcher import EventDispatcher
from xtr_http_message import ServerRequest

from xtr_csp.violation import Report
from xtr_csp.violation.event import ReportEvent

pytestmark = pytest.mark.anyio

REQUEST = ServerRequest("POST", "https://shop.example.com/_csp/report")
REPORT = Report(blocked_uri="https://evil.example/a.js", effective_directive="script-src")


def test_it_carries_the_report_and_the_request_that_posted_it() -> None:
    event = ReportEvent(REPORT, REQUEST)

    assert (event.report, event.request) == (REPORT, REQUEST)


async def test_a_listener_of_its_class_hears_it() -> None:
    heard: list[ReportEvent] = []
    dispatcher = EventDispatcher()
    dispatcher.add_listener(ReportEvent, heard.append)
    event = ReportEvent(REPORT, REQUEST)

    _ = await dispatcher.dispatch(event)

    assert heard == [event]


def test_a_listener_may_stop_it_reaching_the_listeners_after() -> None:
    event = ReportEvent(REPORT, REQUEST)

    event.stop_propagation()

    assert event.is_propagation_stopped()
