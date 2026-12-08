"""What the fixture's application hears of the second step: each sign-in it finished.

The user the finished sign-in carries is recorded as the step announces it,
before anything reloads it again: a test reads which class of user the sign-in
ended with.
"""

from __future__ import annotations

from xtr_event_dispatcher import as_event_listener

# The dispatcher reads the listener's annotation at runtime to find the event
# it hears, so the event class cannot hide under TYPE_CHECKING.
from xtr_security_two_factor.event import TwoFactorAuthenticationCompleteEvent

__all__ = ["FINISHED_USER_CLASSES", "record_the_finished_sign_in"]

#: The class of the user each finished sign-in carried, in the order they finished.
FINISHED_USER_CLASSES: list[type] = []


@as_event_listener
async def record_the_finished_sign_in(event: TwoFactorAuthenticationCompleteEvent) -> None:
    """Record the class of the user the finished sign-in carries."""
    FINISHED_USER_CLASSES.append(type(event.get_token().get_user()))
