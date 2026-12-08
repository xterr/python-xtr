"""Answering a denial of a pending sign-in with its code form."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_http_kernel import ExceptionEvent
from xtr_http_kernel.bridge import Response as FrameworkResponse
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from xtr_security_two_factor._parked_sign_in import parked_sign_in
from xtr_security_two_factor.event.two_factor_authentication_required_event import (
    TwoFactorAuthenticationRequiredEvent,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_event_dispatcher import SubscribedEvents
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_http_kernel.bridge import StarletteHttpFactoryInterface

    from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
        AuthenticationRequiredHandlerInterface,
    )

__all__ = ["PRIORITY", "TwoFactorExceptionListener"]

#: The priority the listener answers a failure at: just above the firewall,
#: which routes a request's failure to its own exception listener at ``1`` —
#: the one that would send a pending sign-in to the login page.
PRIORITY: Final = 2


@final
class TwoFactorExceptionListener(EventSubscriberInterface):
    """Answers an access denied to a pending sign-in with the code form, not the login page.

    A pending sign-in reaches a route its firewall's rules open to it — a page
    open to anyone, say — and the route refuses it something more: a role, a
    finished sign-in. The firewall's own answer to a denial weighs the token,
    finds a sign-in not fully authenticated, and starts the entry point: the
    login page, for a user who already proved the first factor.
    This listener answers first, for the pending sign-ins of its firewall: the
    sign-in is announced as required, and the required handler answers — the
    code form, or a ``401`` naming the providers for a client speaking JSON.

    The pending sign-in is the one the firewall's second step parked on the
    request's state bag, with the form of that firewall: a request it never
    let through — another firewall's, or one no pending sign-in made — is left
    to the firewall, as is any failure that denies no access.

    A plain class: the wiring registers one per firewall on the main
    dispatcher, where the lifecycle announces a request's failure.
    """

    __slots__ = (
        "_authentication_required_handler",
        "_bridge",
        "_event_dispatcher",
        "_firewall_name",
    )

    def __init__(
        self,
        firewall_name: str,
        authentication_required_handler: AuthenticationRequiredHandlerInterface,
        event_dispatcher: EventDispatcherInterface,
        bridge: StarletteHttpFactoryInterface,
    ) -> None:
        """Record the firewall, its required handler, the dispatcher and the bridge.

        Args:
            firewall_name: The firewall whose pending sign-ins the listener
                answers for.
            authentication_required_handler: Answers a pending sign-in refused
                access.
            event_dispatcher: Where a required sign-in is announced.
            bridge: Turns a handler's message response into one the
                lifecycle's event accepts.
        """
        self._firewall_name = firewall_name
        self._authentication_required_handler = authentication_required_handler
        self._event_dispatcher = event_dispatcher
        self._bridge = bridge

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Listen to a request's failure, at :data:`PRIORITY`."""
        return {ExceptionEvent: ("on_kernel_exception", PRIORITY)}

    async def on_kernel_exception(self, event: ExceptionEvent) -> None:
        """Answer an access denied to a pending sign-in this firewall let through with its form."""
        if not _denies_access(event.exception):
            return
        parked = parked_sign_in(event.state)
        if parked is None or parked.form.firewall_name != self._firewall_name:
            return
        request = event.request.with_attribute(SecurityRequestAttributes.STATE_BAG, event.state)
        _ = await self._event_dispatcher.dispatch(
            TwoFactorAuthenticationRequiredEvent(request, parked.token, self._firewall_name),
        )
        response = await self._authentication_required_handler.on_authentication_required(
            request,
            parked.token,
        )
        if isinstance(response, FrameworkResponse):
            event.set_response(response)
            return
        event.set_response(await self._bridge.create_response(response))


def _denies_access(error: BaseException) -> bool:
    """Tell whether ``error``, or one of the errors that caused it, denies access."""
    cause: BaseException | None = error
    while cause is not None:
        if isinstance(cause, AccessDeniedError):
            return True
        cause = cause.__cause__
    return False
