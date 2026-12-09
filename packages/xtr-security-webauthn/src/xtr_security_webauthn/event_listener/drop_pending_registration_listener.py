"""Dropping a session's pending passkey registrations once it signs in or out."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_security_http.event.login_success_event import LoginSuccessEvent
from xtr_security_http.event.logout_event import LogoutEvent
from xtr_security_http.parked_session import parked_session_of

from xtr_security_webauthn.options_storage._session_items import drop_pending

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_event_dispatcher import SubscribedEvents
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["DropPendingRegistrationListener"]


@final
class DropPendingRegistrationListener(EventSubscriberInterface):
    """Drops the registrations a session left pending when it signs in or out.

    A registration's options are made for the user signed in when they were
    asked for; once another sign-in or a sign-out ends that, they belong to
    no one the session still speaks for. A registration finished later checks
    its options were made for the user finishing it anyway; dropping them
    here leaves nothing of the earlier sign-in waiting in the session.

    Heard on the firewall's own dispatcher: after the sign-in's other
    listeners, and before the sign-out ends the session — on a session
    already ended there is nothing to drop. Options kept in a cache are not
    the session's, and wait out their timeout there.
    """

    __slots__ = ()

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Drop after the sign-in's other listeners, and before the session ends at a sign-out."""
        return {
            LoginSuccessEvent: ("on_login_success", -16),
            LogoutEvent: ("on_logout", 16),
        }

    async def on_login_success(self, event: LoginSuccessEvent) -> None:
        """Drop the pending registrations of the session that just signed in."""
        await _drop(event.get_request())

    async def on_logout(self, event: LogoutEvent) -> None:
        """Drop the pending registrations of the session signing out."""
        await _drop(event.get_request())


async def _drop(request: ServerRequestInterface) -> None:
    """Drop the pending registrations of the session ``request`` carries, if any."""
    session = parked_session_of(request)
    if session is not None:
        await drop_pending(session, ceremony="registration")
