"""Keeping a first factor that left a second step pending from passing as a sign-in."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_security_core.event.authentication_success_event import AuthenticationSuccessEvent

from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_event_dispatcher import SubscribedEvents

__all__ = ["PRIORITY", "AuthenticationSuccessEventSuppressor"]

#: The priority the suppressor runs at on the authentication-success event:
#: just below the account post-check (256), which still runs on the first
#: factor — an account the check refuses never reaches its second step — and
#: above every other listener, none of which hears a sign-in that did not
#: happen yet.
PRIORITY: Final = 255


@final
class AuthenticationSuccessEventSuppressor(EventSubscriberInterface):
    """Stops the authentication-success event when the token it carries is pending.

    The event tells the listeners after it that a user authenticated, and a
    pending token stands for one who has not finished: the second factor is
    still owed. So the event goes no further than the account check for it.
    The second step's own success carries the first factor's token, which
    the event announces as it announces any other.

    A plain class: the wiring registers one per firewall, on that firewall's
    own dispatcher, where the event is dispatched.
    """

    __slots__ = ()

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Listen to a settled authentication, at :data:`PRIORITY`."""
        return {AuthenticationSuccessEvent: ("on_login", PRIORITY)}

    def on_login(self, event: AuthenticationSuccessEvent) -> None:
        """Stop the event when its token is a pending one."""
        if isinstance(event.get_authentication_token(), TwoFactorTokenInterface):
            event.stop_propagation()
