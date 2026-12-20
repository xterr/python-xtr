"""A listener recording every failure the lifecycle's exception event announces."""

from __future__ import annotations

from typing import Final

from xtr_event_dispatcher import as_event_listener

# Read at runtime: the dispatcher keys a listener by the event it is annotated with.
from xtr_http_kernel import ExceptionEvent

__all__ = ["ANNOUNCED", "record_the_failure"]

ANNOUNCED: Final[list[BaseException]] = []
"""Every failure announced, in order."""


@as_event_listener()
def record_the_failure(event: ExceptionEvent) -> None:
    """Record the failure announced."""
    ANNOUNCED.append(event.exception)
