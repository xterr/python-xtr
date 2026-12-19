"""A response listener marking every response it sees, so a test reads which ones it saw."""

from __future__ import annotations

from typing import Final

from xtr_event_dispatcher import as_event_listener

# Read at runtime: the dispatcher keys a listener by the event it is annotated with.
from xtr_http_kernel import ResponseEvent  # noqa: TC002 -- read at runtime, see above

__all__ = ["SEEN_HEADER", "mark_the_response"]

SEEN_HEADER: Final = "x-response-listener"


@as_event_listener()
def mark_the_response(event: ResponseEvent) -> None:
    """Say on the response that the response listeners ran for it."""
    event.headers[SEEN_HEADER] = "seen"
