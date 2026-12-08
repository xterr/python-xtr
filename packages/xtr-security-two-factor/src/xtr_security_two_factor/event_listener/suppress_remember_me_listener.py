"""Holding a remembered login's cookie back until its second step is done."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_security_http.authenticator.passport.badge.remember_me_badge import RememberMeBadge
from xtr_security_http.event.login_success_event import LoginSuccessEvent

from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_event_dispatcher import SubscribedEvents

__all__ = ["PRIORITY", "SuppressRememberMeListener"]

#: The priority the listener runs at on the login-success event: below the
#: listener that enables the remember-me badge when the login asked to be
#: remembered (-32), above the one that sets the cookie from it (-64).
PRIORITY: Final = -48


@final
class SuppressRememberMeListener(EventSubscriberInterface):
    """Disables the remember-me cookie of a login that left a second step pending.

    A remember-me cookie signs the browser in again without a password, and
    a remembered sign-in starts no second step: issued after the first factor
    alone, the cookie would let its holder skip the second one the next time.
    So when the login's token is pending and its remember-me badge was
    enabled, the badge is disabled before the cookie is set from it, and the
    pending token is marked :attr:`TwoFactorTokenAttributes.USE_REMEMBER_ME` —
    a flag the session keeps as it is — so the second step asks for the cookie
    again once it completes.

    A login that finished, or one that never asked to be remembered, is left
    as it is.

    A plain class: the wiring registers one per firewall, on that firewall's
    own dispatcher, where the login-success event is dispatched.
    """

    __slots__ = ()

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Listen to a successful login, at :data:`PRIORITY`."""
        return {LoginSuccessEvent: ("on_successful_login", PRIORITY)}

    def on_successful_login(self, event: LoginSuccessEvent) -> None:
        """Move an enabled remember-me ask from the badge onto the pending token."""
        token = event.get_authenticated_token()
        if not isinstance(token, TwoFactorTokenInterface):
            return
        badge = event.get_passport().get_badge(RememberMeBadge)
        if badge is None or not badge.is_enabled():
            return
        _ = badge.disable()
        token.set_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME, value=True)
