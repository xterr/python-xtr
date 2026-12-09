"""What the fixture's application hears: every email the mailer was handed.

A test reads them from the :class:`SentMail` it hands the application in place
of the fixture's own.
"""

from __future__ import annotations

from typing import final

# The container and the dispatcher read the listener's annotations at runtime,
# so what they name cannot hide under TYPE_CHECKING.
from xtr_dependency_injection import Injected, as_service
from xtr_event_dispatcher import as_event_listener
from xtr_mailer.event import MessageEvent

__all__ = ["SentMail", "record_an_email"]


@final
@as_service
class SentMail:
    """Each email the mailer announced, in order."""

    def __init__(self) -> None:
        """Hold no email yet."""
        self.events: list[MessageEvent] = []


@as_event_listener
async def record_an_email(event: MessageEvent, sent: Injected[SentMail]) -> None:
    """Record an email the mailer announced."""
    sent.events.append(event)
