"""What the fixture's application hears of the second step: each sign-in it finished, each code.

The user the finished sign-in carries is recorded as the step announces it,
before anything reloads it again: a test reads which class of user the sign-in
ended with. Each backup code spent is recorded with how many the user has left.
"""

from __future__ import annotations

from xtr_event_dispatcher import as_event_listener

# The dispatcher reads the listener's annotation at runtime to find the event
# it hears, so the event class cannot hide under TYPE_CHECKING.
from xtr_security_two_factor.event import (
    BackupCodeConsumedEvent,
    TwoFactorAuthenticationCompleteEvent,
)

__all__ = [
    "BACKUP_CODES_LEFT",
    "FINISHED_USER_CLASSES",
    "record_a_spent_backup_code",
    "record_the_finished_sign_in",
]

#: The class of the user each finished sign-in carried, in the order they finished.
FINISHED_USER_CLASSES: list[type] = []

#: How many backup codes the user had left after each one spent, in the order they were.
BACKUP_CODES_LEFT: list[int] = []


@as_event_listener
async def record_the_finished_sign_in(event: TwoFactorAuthenticationCompleteEvent) -> None:
    """Record the class of the user the finished sign-in carries."""
    FINISHED_USER_CLASSES.append(type(event.get_token().get_user()))


@as_event_listener
async def record_a_spent_backup_code(event: BackupCodeConsumedEvent) -> None:
    """Record how many backup codes the user has left."""
    BACKUP_CODES_LEFT.append(event.get_remaining_codes())
