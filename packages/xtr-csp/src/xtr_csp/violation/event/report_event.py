"""A browser reported a breach of the policy, and no detector called it noise."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_csp.violation.report import Report

__all__ = ["ReportEvent"]


@final
@dataclass(frozen=True, eq=False)
class ReportEvent(Event):
    """A browser reported a breach of the policy, and no detector called it noise.

    Dispatched by the report endpoint once per report it keeps, before the
    report is logged: a listener may count it, forward it, or alert on it.
    What it carries came from whoever posted it — treat it as a hint, never
    as evidence.

    Attributes:
        report: The report, as the browser sent it.
        request: The request that posted it: its ``User-Agent`` and the
            address it came from.
    """

    report: Report
    request: ServerRequestInterface
