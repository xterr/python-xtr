"""A listener keeping every report the endpoint dispatches, for the test to read."""

from __future__ import annotations

from typing import Final

from xtr_event_dispatcher import as_event_listener

from xtr_csp.violation.event import ReportEvent

HEARD: Final[list[ReportEvent]] = []


@as_event_listener(ReportEvent)
def heard(event: ReportEvent) -> None:
    HEARD.append(event)
