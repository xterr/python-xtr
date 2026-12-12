"""A dispatcher that keeps every event announced on it, in the order announced."""

from __future__ import annotations

from typing import final

from xtr_event_dispatcher import EventDispatcher
from xtr_security_http.event import FactorChangedEvent

__all__ = ["Announcements"]


@final
class Announcements:
    """A dispatcher, and every event of the classes it listens for, as they were announced.

    The step under test announces on ``dispatcher``; a test reads what was
    announced, in order, rather than asserting how a mock was called.
    """

    def __init__(self, *event_classes: type) -> None:
        """Listen for every event of ``event_classes``."""
        self.events: list[object] = []
        self.dispatcher = EventDispatcher()
        for event_class in event_classes:
            self.dispatcher.add_listener(event_class, self._record)

    def kinds(self) -> list[type]:
        """Return the class of every event announced, in order."""
        return [type(event) for event in self.events]

    def factor_changes(self) -> list[tuple[str, str, str, str, str | None]]:
        """Return every change of factors announced, as who, where, what, how and told where.

        Each is the user's identifier, the realm, the kind of factor, the
        change and the address its notice goes to instead of the confirmed one.
        """
        return [
            (
                event.get_user().get_user_identifier(),
                event.get_realm(),
                event.get_kind(),
                event.get_change(),
                event.get_notice_recipient(),
            )
            for event in self.events
            if isinstance(event, FactorChangedEvent)
        ]

    def _record(self, event: object) -> None:
        self.events.append(event)
