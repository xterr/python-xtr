"""Preparing, once the response is decided, the provider a pending sign-in was asked to prepare.

A dispatcher keeps its listeners for the application's life, and a listener the
dispatcher keeps cannot hold what belongs to one request — the storage the
pending token is read from and recorded on. This listener is a function
instead: the container fills its injected parameters on every call, from the
unit of work the request opened, so the storage it reads is the request's own.
"""

from __future__ import annotations

from typing import Final

# The dispatcher reads the listener's signature at runtime to find its event
# and to fill the providers and the storage from the container, so all three
# stay importable here.
from xtr_dependency_injection import (
    Injected,  # noqa: TC002 -- the dispatcher and the container read this annotation at runtime
)
from xtr_event_dispatcher import as_event_listener
from xtr_http_kernel import ResponseEvent
from xtr_security_core.authentication.token.storage.token_storage_interface import (  # noqa: TC002 -- the dispatcher and the container read this annotation at runtime
    TokenStorageInterface,
)
from xtr_security_http.parked_session import parked_session_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from xtr_security_two_factor.email._send_notices import note_send_failed
from xtr_security_two_factor.exception.auth_code_not_sent_error import AuthCodeNotSentError
from xtr_security_two_factor.exception.unexpected_token_error import UnexpectedTokenError
from xtr_security_two_factor.exception.unknown_two_factor_provider_error import (
    UnknownTwoFactorProviderError,
)

from ._preparation_asks import take_asked_preparation
from .token_preparation_recorder import TokenPreparationRecorder
from .two_factor_provider_registry import (
    TwoFactorProviderRegistry,  # noqa: TC001 -- the dispatcher and the container read this annotation at runtime
)

__all__ = ["PRIORITY", "prepare_two_factor_provider"]

#: The priority the provider is prepared at, as the response is decided: above
#: the write-back of the token into its session (``0``) and the session's own
#: save (``-1000``), so the token the session keeps knows its provider was
#: prepared.
PRIORITY: Final = 16


@as_event_listener(ResponseEvent, priority=PRIORITY)
async def prepare_two_factor_provider(
    event: ResponseEvent,
    provider_registry: Injected[TwoFactorProviderRegistry],
    token_storage: Injected[TokenStorageInterface],
) -> None:
    """Prepare the provider the request asked for, and record it prepared on the pending token.

    Nothing is asked of a request no moment of the second step asked a
    preparation of. A provider already prepared for the pending sign-in is not
    prepared again: asking twice sends nothing twice. A pending sign-in gone
    from the storage by the time the response is decided — a logout, the
    sign-in finished — prepares nothing, and neither does a provider the
    application no longer registers: its code would never be checked.

    A provider whose message could not be sent — the mailer refusing the
    email of a code — fails neither the response nor the sign-in: the page
    showing the form is told once, through the session, that the code could
    not be sent, and the provider is left unprepared, so the form shown again
    tries again. The sign-in may prove another factor meanwhile.
    """
    asked = take_asked_preparation(event.state)
    if asked is None:
        return
    pending = asked.token
    provider_name = pending.get_current_two_factor_provider()
    user = pending.get_user()
    if provider_name is None or user is None:
        return
    preparation_recorder = TokenPreparationRecorder(token_storage)
    firewall_name = pending.get_firewall_name()
    try:
        if preparation_recorder.is_two_factor_provider_prepared(firewall_name, provider_name):
            return
        provider = provider_registry.get_provider(provider_name)
    except UnexpectedTokenError, UnknownTwoFactorProviderError:
        return
    try:
        await provider.prepare_authentication(user, asked.realm)
    except AuthCodeNotSentError:
        session = parked_session_of(
            event.request.with_attribute(SecurityRequestAttributes.STATE_BAG, event.state),
        )
        if session is not None:
            await note_send_failed(session)
        return
    preparation_recorder.set_two_factor_provider_prepared(firewall_name, provider_name)
