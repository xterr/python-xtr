"""Keeping a re-authentication asked for until the second factor answers it too."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_security_http.event.login_success_event import LoginSuccessEvent
from xtr_security_http.parked_session import parked_session_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_event_dispatcher import SubscribedEvents

__all__ = ["PRIORITY", "ReAuthenticationListener"]

#: The priority the listener runs at on the login-success event: the default.
#: The login form ended the re-authentication in its success handler, which
#: runs before the event is announced.
PRIORITY: Final = 0


@final
class ReAuthenticationListener(EventSubscriberInterface):
    """Keeps a re-authentication asked for until a login's second factor is proven too.

    A re-authentication — an authorization server's ``prompt=login``, a
    recent sign-in demanded — is a mark the session keeps, which the login
    form removes as soon as its password is proven. A login that left a second
    step pending has answered half of it: abandoned, the step would leave the
    next password free to skip the second factor through a trusted browser.

    So for a pending token marked
    :attr:`~xtr_security_two_factor.authentication.token.TwoFactorTokenAttributes.RE_AUTHENTICATION`
    — the request its first factor answered — the mark is put back in the
    session; and a login a proven code finished removes it: the
    re-authentication is answered. Any other login is left alone.

    Put back, the mark lasts until a second factor is proven on that session,
    not until the sign-in that asked for it ends: a step abandoned leaves it
    there, and the next login of the session honours no trusted browser
    either, though nothing asked it to sign in afresh. The safe side: that
    login proves the code again, and ends the mark.

    A plain class: the wiring registers one per firewall, on that firewall's
    own dispatcher, where the login-success event is dispatched.
    """

    __slots__ = ()

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Listen to a successful login, at :data:`PRIORITY`."""
        return {LoginSuccessEvent: ("on_successful_login", PRIORITY)}

    async def on_successful_login(self, event: LoginSuccessEvent) -> None:
        """Ask again for a re-authentication still pending; end one a proven code answered."""
        session = parked_session_of(event.get_request())
        if session is None:
            return
        token = event.get_authenticated_token()
        if isinstance(token, TwoFactorTokenInterface):
            if token.has_attribute(TwoFactorTokenAttributes.RE_AUTHENTICATION):
                await session.set(
                    SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE,
                    token.get_attribute(TwoFactorTokenAttributes.RE_AUTHENTICATION),
                )
            return
        credentials = event.get_passport().get_badge(TwoFactorCodeCredentials)
        if credentials is not None and credentials.is_resolved():
            _ = await session.remove(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE)
