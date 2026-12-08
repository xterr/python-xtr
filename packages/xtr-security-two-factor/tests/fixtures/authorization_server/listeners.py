"""What the deployment hears of a first factor: in one environment, a passkey's word for it.

No passkey authenticator ships with the family yet, so the passport a form
login makes stands in for one: in :data:`PASSKEY_PROMPT_ENV`, the method badge
the password left on it is replaced with the one a passkey checking its holder
leaves — a key held, the holder present, and several factors proven at once.
The second step reads that badge and starts no step, exactly as it would for
the passkey itself.
"""

from __future__ import annotations

from xtr_dependency_injection import when
from xtr_event_dispatcher import as_event_listener
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_http.authenticator.passport.badge.authentication_method_badge import (
    AuthenticationMethodBadge,
)

# The dispatcher reads the listener's annotation at runtime to find the event
# it hears, so the event class cannot hide under TYPE_CHECKING.
from xtr_security_http.event.check_passport_event import CheckPassportEvent

from tests.fixtures.authorization_server.config import PASSKEY_PROMPT_ENV

__all__ = ["state_a_passkey_checking_its_holder"]


@when(PASSKEY_PROMPT_ENV)
@as_event_listener
async def state_a_passkey_checking_its_holder(event: CheckPassportEvent) -> None:
    """State, on a password's passport, the methods a passkey checking its holder proves."""
    passport = event.get_passport()
    badge = passport.get_badge(AuthenticationMethodBadge)
    if badge is None or AuthenticationMethod.PASSWORD not in badge.get_methods():
        return
    _ = passport.add_badge(
        AuthenticationMethodBadge(
            AuthenticationMethod.HARDWARE_KEY,
            AuthenticationMethod.USER_PRESENCE,
            AuthenticationMethod.MULTIPLE_FACTORS,
        ),
    )
