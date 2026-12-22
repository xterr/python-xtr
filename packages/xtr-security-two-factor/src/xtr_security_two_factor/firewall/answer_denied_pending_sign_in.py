"""Answering a denial of a pending sign-in with its code form, through its firewall's own handler.

A dispatcher keeps its listeners for the application's life, and a listener the
dispatcher keeps cannot hold what belongs to one request — a required handler
the application registered ``scoped``, say, reading the request's session. This
listener is a function instead: the container fills its injected parameters on
every call, from the unit of work the request opened, so the required handler
it reaches is the request's own. It builds the firewall's
:class:`TwoFactorExceptionListener` for the call and lets it answer.
"""

from __future__ import annotations

# The dispatcher reads the listener's signature at runtime to find its event
# and to fill the handlers, the dispatcher and the bridge from the container,
# so all of them stay importable here.
from xtr_dependency_injection import (
    Injected,  # noqa: TC002 -- the dispatcher and the container read this annotation at runtime
    ServiceLocator,  # noqa: TC002 -- the dispatcher and the container read this annotation at runtime
)
from xtr_event_dispatcher import as_event_listener
from xtr_event_dispatcher_contracts import (
    EventDispatcherInterface,  # noqa: TC002 -- the dispatcher and the container read this annotation at runtime
)
from xtr_http_kernel import ExceptionEvent
from xtr_http_kernel.bridge import (
    StarletteHttpFactoryInterface,  # noqa: TC002 -- the dispatcher and the container read this annotation at runtime
)

from xtr_security_two_factor._parked_sign_in import parked_sign_in
from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
    AuthenticationRequiredHandlerInterface,  # noqa: TC001 -- the dispatcher and the container read this annotation at runtime
)

from .two_factor_exception_listener import PRIORITY, TwoFactorExceptionListener, denies_access

__all__ = ["answer_denied_pending_sign_in", "required_answer_name"]


def required_answer_name(firewall_name: str) -> str:
    """Return the qualifier this listener reaches the firewall's required handler under."""
    return f"{firewall_name}#two_factor_required_answer"


@as_event_listener(ExceptionEvent, priority=PRIORITY)
async def answer_denied_pending_sign_in(
    event: ExceptionEvent,
    required_handlers: Injected[ServiceLocator[AuthenticationRequiredHandlerInterface]],
    event_dispatcher: Injected[EventDispatcherInterface],
    bridge: Injected[StarletteHttpFactoryInterface],
) -> None:
    """Answer a denial of the pending sign-in parked on the request, as its firewall's step would.

    Any other failure, and a request no second step parked a sign-in on, is
    left to the firewall, and no required handler is built for it. Every
    firewall parking a sign-in registers the alias its handler is reached
    through, so a missing one is a wiring fault, raised as the locator's own
    error rather than answered with the login page.
    """
    parked = parked_sign_in(event.state)
    if parked is None or not denies_access(event.exception):
        return
    firewall_name = parked.form.firewall_name
    listener = TwoFactorExceptionListener(
        firewall_name,
        await required_handlers.get(required_answer_name(firewall_name)),
        event_dispatcher,
        bridge,
    )
    await listener.on_kernel_exception(event)
