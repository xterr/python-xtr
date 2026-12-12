"""What the console's deployment hears of a change of a user's factors."""

from __future__ import annotations

from xtr_event_dispatcher import as_event_listener

# The dispatcher reads the listener's annotation at runtime to find the event
# it hears, so the event class cannot hide under TYPE_CHECKING.
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from tests.support.announcements import Announcements

__all__ = ["FACTOR_CHANGES", "record_a_factor_change"]

#: Each change of factors the main dispatcher announced, in the order it did.
FACTOR_CHANGES = Announcements()


@as_event_listener
async def record_a_factor_change(event: FactorChangedEvent) -> None:
    """Record a change of factors announced."""
    FACTOR_CHANGES.events.append(event)
