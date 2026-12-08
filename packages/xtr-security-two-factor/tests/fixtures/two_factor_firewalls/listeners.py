"""What the fixture's application hears of the second step: each sign-in it finished, each code.

The user the finished sign-in carries is recorded as the step announces it,
before anything reloads it again: a test reads which class of user the sign-in
ended with. Each backup code spent is recorded with how many the user has left.
Each copied trust cookie is recorded with the user it was issued to. Each login
that succeeded is recorded with its firewall and the class of its token. Each
email the mailer is handed is recorded as the mailer announced it.
"""

from __future__ import annotations

from xtr_event_dispatcher import as_event_listener
from xtr_mailer.event import MessageEvent

# The dispatcher reads the listener's annotation at runtime to find the event
# it hears, so the event class cannot hide under TYPE_CHECKING.
from xtr_security_http.event.login_success_event import LoginSuccessEvent

from xtr_security_two_factor.event import (
    BackupCodeConsumedEvent,
    TrustedDeviceTheftEvent,
    TwoFactorAuthenticationCompleteEvent,
)

__all__ = [
    "BACKUP_CODES_LEFT",
    "EMAILS",
    "FINISHED_USER_CLASSES",
    "SUCCESSFUL_LOGINS",
    "TRUSTED_DEVICE_THEFTS",
    "record_a_copied_trust_cookie",
    "record_a_spent_backup_code",
    "record_a_successful_login",
    "record_an_email",
    "record_the_finished_sign_in",
]

#: The class of the user each finished sign-in carried, in the order they finished.
FINISHED_USER_CLASSES: list[type] = []

#: How many backup codes the user had left after each one spent, in the order they were.
BACKUP_CODES_LEFT: list[int] = []

#: The user each copied trust cookie was issued to, in the order they came back.
TRUSTED_DEVICE_THEFTS: list[str] = []

#: The firewall and the class of the token of each login that succeeded, in order.
SUCCESSFUL_LOGINS: list[tuple[str, str]] = []

#: Each email the mailer announced, in the order it did.
EMAILS: list[MessageEvent] = []


@as_event_listener
async def record_the_finished_sign_in(event: TwoFactorAuthenticationCompleteEvent) -> None:
    """Record the class of the user the finished sign-in carries."""
    FINISHED_USER_CLASSES.append(type(event.get_token().get_user()))


@as_event_listener
async def record_a_spent_backup_code(event: BackupCodeConsumedEvent) -> None:
    """Record how many backup codes the user has left."""
    BACKUP_CODES_LEFT.append(event.get_remaining_codes())


@as_event_listener
async def record_a_copied_trust_cookie(event: TrustedDeviceTheftEvent) -> None:
    """Record the user a copied trust cookie was issued to."""
    TRUSTED_DEVICE_THEFTS.append(event.get_user().get_user_identifier())


@as_event_listener
async def record_a_successful_login(event: LoginSuccessEvent) -> None:
    """Record the firewall and the class of the token of a login that succeeded."""
    SUCCESSFUL_LOGINS.append(
        (event.get_firewall_name(), type(event.get_authenticated_token()).__name__),
    )


@as_event_listener
async def record_an_email(event: MessageEvent) -> None:
    """Record an email the mailer announced."""
    EMAILS.append(event)
