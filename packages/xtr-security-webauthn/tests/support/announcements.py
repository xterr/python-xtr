"""A dispatcher that keeps every event announced on it, in the order announced."""

from __future__ import annotations

from typing import final

from xtr_event_dispatcher import EventDispatcher

__all__ = ["Announcements"]


@final
class Announcements:
    """A dispatcher, and every event of the classes it listens for, as they were announced.

    The code under test announces on ``dispatcher``; a test reads what was
    announced, in order, rather than asserting how a mock was called.
    """

    def __init__(self, *event_classes: type) -> None:
        """Listen for every event of ``event_classes``."""
        self.events: list[object] = []
        self.dispatcher: EventDispatcher = EventDispatcher()
        for event_class in event_classes:
            self.dispatcher.add_listener(event_class, self._record)

    def kinds(self) -> list[type]:
        """Return the class of every event announced, in order."""
        return [type(event) for event in self.events]

    def _record(self, event: object) -> None:
        self.events.append(event)
