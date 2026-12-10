"""What the fixture's application hears: every change of a user's factors.

A test reads the changes from the :class:`FactorChanges` it hands the
application in place of the fixture's own.
"""

from __future__ import annotations

from typing import final

from xtr_dependency_injection import (
    Injected,
    as_service,
)
from xtr_event_dispatcher import as_event_listener

# The dispatcher reads the listener's annotation at runtime to find the event
# it hears, so the event class cannot hide under TYPE_CHECKING.
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

__all__ = ["FactorChanges", "record_a_factor_change"]


@final
@as_service
class FactorChanges:
    """Each change the application was told of, as ``(user, kind, change)``, in order."""

    def __init__(self) -> None:
        """Hold no change yet."""
        self.changes: list[tuple[str, str, str]] = []


@as_event_listener
async def record_a_factor_change(
    event: FactorChangedEvent, changes: Injected[FactorChanges]
) -> None:
    """Record whose factor of which kind changed, and how."""
    changes.changes.append(
        (event.get_user().get_user_identifier(), event.get_kind(), event.get_change())
    )
