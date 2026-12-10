"""What the fixture's application does when a user's factors change: it moves their stamp on."""

from __future__ import annotations

# The container reads the listener's annotations at runtime, so what they name
# cannot hide under TYPE_CHECKING.
from xtr_dependency_injection import Injected
from xtr_event_dispatcher import as_event_listener

# The dispatcher reads the listener's annotation at runtime to find the event
# it hears, so the event class cannot hide under TYPE_CHECKING.
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from tests.fixtures.remembered_passkeys.users import Stamps

__all__ = ["move_the_stamp_on"]


@as_event_listener
async def move_the_stamp_on(event: FactorChangedEvent, stamps: Injected[Stamps]) -> None:
    """Move the user's stamp on, retiring every remember-me cookie signed over the old one."""
    stamps.move_on(event.get_user().get_user_identifier())
