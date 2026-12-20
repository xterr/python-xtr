"""What answers a browser posting the violation reports of the application's policy."""

from __future__ import annotations

import json
from dataclasses import asdict

# The container reads the constructor's annotations when it builds the controller,
# so every type they name — the logger's channel included — stays importable here.
from typing import TYPE_CHECKING, Annotated, Final, cast, final

from xtr_dependency_injection import Target
from xtr_event_dispatcher_contracts import (
    EventDispatcherInterface,  # noqa: TC002 -- read at runtime, as above
)
from xtr_logging_contracts import Level, LoggerInterface

from xtr_csp.exception import InvalidReportError
from xtr_csp.violation.event import ReportEvent
from xtr_csp.violation.filter import Filter  # noqa: TC001 -- read at runtime, as above
from xtr_csp.violation.report import Report

if TYPE_CHECKING:
    from xtr_http_message_contracts import (
        ResponseInterface,
        ServerRequestInterface,
        StreamInterface,
    )

__all__ = ["LOG_CHANNEL", "ContentSecurityPolicyController"]

#: The logging channel each report kept is logged on.
LOG_CHANNEL: Final = "csp"

#: The most bytes of a body read as reports: a browser's batch is far smaller.
_LARGEST_BODY: Final = 64 * 1024
_REPORTS_MEDIA_TYPE: Final = "application/reports+json"
_LOGGED: Final = "Content security policy violation reported"
_PLAIN_TEXT: Final = "text/plain; charset=utf-8"
_NO_CONTENT: Final = 204
_BAD_REQUEST: Final = 400
_LENGTH_REQUIRED: Final = 411
_CONTENT_TOO_LARGE: Final = 413


@final
class ContentSecurityPolicyController:
    """Receives the violation reports browsers post, in either format they send.

    A legacy ``application/csp-report`` body holds one report; an
    ``application/reports+json`` body is a Reporting API batch, whose policy
    violations are read and whose other reports are left out. A body under any
    other media type is read as a legacy report, as some browsers label it
    ``application/json``.

    Each report no detector of ``report_filter`` calls noise is dispatched as a
    :class:`~xtr_csp.violation.event.ReportEvent`, then logged. The browser
    is answered ``204`` either way: it neither retries nor reads the answer.

    Anyone can post here, so a report is a hint, never evidence. Nothing is
    stored, nothing is authenticated and nothing is rate limited — an
    application that forwards reports somewhere costly limits them in its own
    listener.
    """

    __slots__ = ("_dispatcher", "_log_level", "_logger", "_report_filter")

    def __init__(
        self,
        report_filter: Filter,
        dispatcher: EventDispatcherInterface,
        logger: Annotated[LoggerInterface, Target(LOG_CHANNEL)],
        log_level: Level = Level.NOTICE,
    ) -> None:
        """Receive reports, dropping the noise ``report_filter`` tells.

        Args:
            report_filter: Tells the reports that are noise.
            dispatcher: Where each report kept is announced.
            logger: Where each report kept is logged — the ``csp`` channel.
            log_level: The level each report kept is logged at.
        """
        self._report_filter = report_filter
        self._dispatcher = dispatcher
        self._logger = logger
        self._log_level = log_level

    async def index_action[R: ResponseInterface](
        self,
        request: ServerRequestInterface,
        response: R,
    ) -> R:
        """Read the reports ``request`` carries, and answer the browser that posted them.

        Args:
            request: The request that arrived.
            response: The response to answer with, to fill in and give back.

        A body declaring a ``Content-Length`` over 64 KiB is refused unread;
        any other is read no further than its 64 KiB and one byte, so one sent
        without a length, or longer than it declared, costs no more. A length
        that is no number is left to the body.

        Returns:
            ``response``: ``204`` once the reports are read; ``411`` for an
            empty body; ``413`` for one over 64 KiB; ``400`` for one that is
            not a report.
        """
        declared = request.get_header_line("content-length")
        if declared.isascii() and declared.isdigit() and int(declared) > _LARGEST_BODY:
            return await _refused(response, _CONTENT_TOO_LARGE, "The report is over 64 KiB.")
        body = await _read_at_most(request.get_body(), _LARGEST_BODY + 1)
        if not body:
            return await _refused(response, _LENGTH_REQUIRED, "The report is empty.")
        if len(body) > _LARGEST_BODY:
            return await _refused(response, _CONTENT_TOO_LARGE, "The report is over 64 KiB.")
        try:
            reports = _read(request.get_header_line("content-type"), body)
        except InvalidReportError as invalid:
            return await _refused(response, _BAD_REQUEST, f"{invalid}.")

        user_agent = request.get_header_line("user-agent") or None
        for report in reports:
            if self._report_filter.filter(report, request):
                continue
            _ = await self._dispatcher.dispatch(ReportEvent(report, request))
            self._logger.log(
                self._log_level,
                _LOGGED,
                {"csp-report": _sent(report), "user-agent": user_agent},
            )
        return response.with_status(_NO_CONTENT)


async def _read_at_most(body: StreamInterface, length: int) -> bytes:
    """Return ``body`` from its first byte, stopping once ``length`` bytes are read.

    Read a chunk at a time, as the stream hands it out: a body arriving off a
    wire answers a read with what has come so far, and only an empty read is
    its end.
    """
    if body.is_seekable():
        await body.rewind()
    chunks: list[bytes] = []
    remaining = length
    while remaining > 0:
        chunk = await body.read(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _read(content_type: str, body: bytes) -> tuple[Report, ...]:
    """Return the reports ``body`` holds, read as the format ``content_type`` names.

    Raises:
        InvalidReportError: When the body is not JSON, or not in that format.
            Raised with nothing chained: the error it replaces may quote the body.
    """
    try:
        payload = cast("object", json.loads(body))
    except ValueError, RecursionError:  # nested too deep to parse is not JSON either
        raise InvalidReportError("the body is not JSON") from None
    if content_type.partition(";")[0].strip().lower() == _REPORTS_MEDIA_TYPE:
        if not isinstance(payload, list):
            raise InvalidReportError("the body is not a batch of reports")
        return Report.from_reporting_api(cast("list[object]", payload))
    if not isinstance(payload, dict):
        raise InvalidReportError("the body is not a report object")
    return (Report.from_legacy(cast("dict[str, object]", payload)),)


def _sent(report: Report) -> dict[str, object]:
    """Return the fields of ``report`` the browser sent, by name."""
    fields = cast("dict[str, object]", asdict(report))
    return {name: value for name, value in fields.items() if value is not None}


async def _refused[R: ResponseInterface](response: R, status_code: int, reason: str) -> R:
    """Return ``response`` refusing the report under ``status_code``, saying why as text."""
    refused = response.with_status(status_code).with_header("Content-Type", _PLAIN_TEXT)
    _ = await refused.get_body().write(reason.encode())
    return refused
