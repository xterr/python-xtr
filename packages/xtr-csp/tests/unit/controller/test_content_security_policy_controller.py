from __future__ import annotations

import json
from typing import TYPE_CHECKING, final

import pytest
from xtr_event_dispatcher import EventDispatcher
from xtr_http_message import Response, ServerRequest
from xtr_logging_contracts import Level

from tests.support.metered_stream import MeteredStream
from tests.support.recording_logger import RecordingLogger
from xtr_csp.controller import ContentSecurityPolicyController
from xtr_csp.violation import Report
from xtr_csp.violation.event import ReportEvent
from xtr_csp.violation.filter import Filter, SchemesNoiseDetector

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_message_contracts import StreamInterface

pytestmark = pytest.mark.anyio

LEGACY = "application/csp-report"
REPORTS = "application/reports+json"
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64)"
BLOCKED = {
    "document-uri": "https://shop.example.com/books",
    "violated-directive": "script-src",
    "blocked-uri": "https://evil.example/a.js",
}
VIOLATION = {
    "type": "csp-violation",
    "body": {"blockedURL": "inline", "effectiveDirective": "script-src-elem"},
}


@final
class Endpoint:
    """The controller, with what it dispatched and logged kept for the test to read."""

    def __init__(self, log_level: Level | None = None) -> None:
        self.events: list[ReportEvent] = []
        self.logger = RecordingLogger()
        dispatcher = EventDispatcher()
        dispatcher.add_listener(ReportEvent, self.events.append)
        report_filter = Filter([SchemesNoiseDetector()])
        self.controller = (
            ContentSecurityPolicyController(report_filter, dispatcher, self.logger)
            if log_level is None
            else ContentSecurityPolicyController(report_filter, dispatcher, self.logger, log_level)
        )

    async def post(
        self, body: bytes, content_type: str = LEGACY, user_agent: str | None = USER_AGENT
    ) -> int:
        headers = {"Content-Type": content_type}
        if user_agent is not None:
            headers["User-Agent"] = user_agent
        return await self.answer(_request(body, headers))

    async def answer(self, request: ServerRequest) -> int:
        answered = await self.controller.index_action(request, Response())
        return answered.get_status_code()


def _request(body: bytes | StreamInterface, headers: Mapping[str, str]) -> ServerRequest:
    return ServerRequest("POST", "https://shop.example.com/_csp/report", headers, body)


def _legacy(fields: Mapping[str, object]) -> bytes:
    return json.dumps({"csp-report": fields}).encode()


async def test_a_legacy_report_is_accepted_with_no_content() -> None:
    assert await Endpoint().post(_legacy(BLOCKED)) == 204


async def test_a_legacy_report_is_dispatched_with_the_request_that_posted_it() -> None:
    endpoint = Endpoint()

    _ = await endpoint.post(_legacy(BLOCKED))

    (event,) = endpoint.events
    assert event.report == Report.from_legacy({"csp-report": BLOCKED})
    assert event.request.get_header_line("user-agent") == USER_AGENT


async def test_a_kept_report_is_logged_with_what_it_reported_and_who_sent_it() -> None:
    endpoint = Endpoint()

    _ = await endpoint.post(_legacy(BLOCKED))

    ((level, _, context),) = endpoint.logger.records
    assert level == Level.NOTICE
    assert context == {
        "csp-report": {
            "document_uri": "https://shop.example.com/books",
            "blocked_uri": "https://evil.example/a.js",
            "effective_directive": "script-src",
            "violated_directive": "script-src",
        },
        "user-agent": USER_AGENT,
    }


async def test_a_report_is_logged_at_the_level_configured() -> None:
    endpoint = Endpoint(Level.WARNING)

    _ = await endpoint.post(_legacy(BLOCKED))

    assert [level for level, _, _ in endpoint.logger.records] == [Level.WARNING]


async def test_a_report_sent_with_no_user_agent_is_logged_with_none() -> None:
    endpoint = Endpoint()

    _ = await endpoint.post(_legacy(BLOCKED), user_agent=None)

    assert endpoint.logger.records[0][2]["user-agent"] is None


async def test_a_reporting_api_batch_is_accepted_with_no_content() -> None:
    body = json.dumps([VIOLATION]).encode()

    assert await Endpoint().post(body, REPORTS) == 204


async def test_every_violation_of_a_batch_is_dispatched_and_logged() -> None:
    endpoint = Endpoint()
    other = {"type": "csp-violation", "body": {"blockedURL": "https://cdn.example/b.js"}}
    deprecation = {"type": "deprecation", "body": {"id": "x"}}

    _ = await endpoint.post(json.dumps([VIOLATION, deprecation, other]).encode(), REPORTS)

    assert [event.report.blocked_uri for event in endpoint.events] == [
        "inline",
        "https://cdn.example/b.js",
    ]
    assert len(endpoint.logger.records) == 2


async def test_the_media_type_is_read_without_its_parameters_and_in_any_case() -> None:
    body = json.dumps([VIOLATION]).encode()
    endpoint = Endpoint()

    _ = await endpoint.post(body, "Application/Reports+JSON; charset=utf-8")

    assert len(endpoint.events) == 1


async def test_a_report_under_another_media_type_is_read_as_a_legacy_one() -> None:
    endpoint = Endpoint()

    _ = await endpoint.post(_legacy(BLOCKED), "application/json")

    assert len(endpoint.events) == 1


async def test_noise_is_accepted_but_neither_dispatched_nor_logged() -> None:
    endpoint = Endpoint()
    extension = {**BLOCKED, "blocked-uri": "chrome-extension://abcdef/x.js"}

    status = await endpoint.post(_legacy(extension))

    assert (status, endpoint.events, endpoint.logger.records) == (204, [], [])


async def test_an_empty_body_is_refused_as_having_no_length() -> None:
    endpoint = Endpoint()

    status = await endpoint.post(b"")

    assert (status, endpoint.events, endpoint.logger.records) == (411, [], [])


async def test_a_body_over_64_kib_is_refused_as_too_large() -> None:
    endpoint = Endpoint()
    body = _legacy({**BLOCKED, "script-sample": "x" * 65_536})

    status = await endpoint.post(body)

    assert (status, endpoint.events) == (413, [])


async def test_a_body_of_64_kib_exactly_is_read() -> None:
    padding = 65_536 - len(_legacy({**BLOCKED, "script-sample": ""}))
    body = _legacy({**BLOCKED, "script-sample": "x" * padding})

    assert (len(body), await Endpoint().post(body)) == (65_536, 204)


async def test_a_body_declared_over_64_kib_is_refused_without_being_read() -> None:
    endpoint = Endpoint()
    body = MeteredStream(_legacy(BLOCKED), 1024)

    status = await endpoint.answer(
        _request(body, {"Content-Type": LEGACY, "Content-Length": "65537"})
    )

    assert (status, body.read_length, endpoint.events) == (413, 0, [])


async def test_a_body_declared_at_64_kib_exactly_is_read() -> None:
    padding = 65_536 - len(_legacy({**BLOCKED, "script-sample": ""}))
    body = _legacy({**BLOCKED, "script-sample": "x" * padding})

    status = await Endpoint().answer(
        _request(body, {"Content-Type": LEGACY, "Content-Length": "65536"})
    )

    assert status == 204


async def test_a_body_sent_without_a_length_is_read_no_further_than_past_64_kib() -> None:
    endpoint = Endpoint()
    body = MeteredStream(b" " * 1_000_000, 1000)

    status = await endpoint.answer(_request(body, {"Content-Type": LEGACY}))

    assert (status, body.read_length, endpoint.events) == (413, 65_537, [])


async def test_a_body_longer_than_its_declared_length_is_read_no_further_than_past_64_kib() -> None:
    body = MeteredStream(b" " * 1_000_000, 4096)

    status = await Endpoint().answer(
        _request(body, {"Content-Type": LEGACY, "Content-Length": "120"})
    )

    assert (status, body.read_length) == (413, 65_537)


async def test_a_report_arriving_a_few_bytes_at_a_time_is_read_whole() -> None:
    endpoint = Endpoint()
    body = MeteredStream(_legacy(BLOCKED), 7)

    status = await endpoint.answer(_request(body, {"Content-Type": LEGACY}))

    assert (status, [event.report.blocked_uri for event in endpoint.events]) == (
        204,
        ["https://evil.example/a.js"],
    )


@pytest.mark.parametrize("length", ["many", "-1", "1_000", "", "12, 12"])
async def test_a_declared_length_that_is_no_number_is_left_to_the_body(length: str) -> None:
    body = _legacy(BLOCKED)

    status = await Endpoint().answer(
        _request(body, {"Content-Type": LEGACY, "Content-Length": length})
    )

    assert status == 204


async def test_a_body_something_else_read_first_is_read_from_its_first_byte() -> None:
    endpoint = Endpoint()
    request = _request(_legacy(BLOCKED), {"Content-Type": LEGACY})
    _ = await request.get_body().get_contents()

    assert (await endpoint.answer(request), len(endpoint.events)) == (204, 1)


@pytest.mark.parametrize(
    ("body", "content_type"),
    [
        (b"not json", LEGACY),
        (b"\xff\xfe", LEGACY),
        (b"[" * 60_000, REPORTS),
        (json.dumps([BLOCKED]).encode(), LEGACY),
        (json.dumps({"csp-report": BLOCKED}).encode(), REPORTS),
        (json.dumps({"report": BLOCKED}).encode(), LEGACY),
        (_legacy({"line-number": "12"}), LEGACY),
    ],
    ids=[
        "not json",
        "not text",
        "nested too deep",
        "a batch as a legacy report",
        "a legacy report as a batch",
        "no csp-report",
        "a field of the wrong type",
    ],
)
async def test_a_body_that_is_no_report_is_refused_as_a_bad_request(
    body: bytes, content_type: str
) -> None:
    endpoint = Endpoint()

    status = await endpoint.post(body, content_type)

    assert (status, endpoint.events, endpoint.logger.records) == (400, [], [])
