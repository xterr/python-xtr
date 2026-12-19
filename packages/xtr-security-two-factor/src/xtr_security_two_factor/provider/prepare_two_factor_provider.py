"""Preparing the provider a pending sign-in was asked to prepare, once, before its session is kept.

A dispatcher keeps its listeners for the application's life, and a listener the
dispatcher keeps cannot hold what belongs to one request — the storage the
pending token is read from and recorded on. These listeners are functions
instead: the container fills their injected parameters on every call, from the
unit of work the request opened, so the storage each reads is the request's own.

The code form asks as it is announced, before the page rendering it runs, and
is prepared right then: the page shows what became of the code — sent, held
back, refused by the mailer — on its first display. Every other moment asks
while the response is still being decided, and is prepared once it is.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import TYPE_CHECKING, Final, cast

# The dispatcher reads each listener's signature at runtime to find its event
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

from xtr_security_two_factor.email._send_notices import forget_send_notice, note_send_failed
from xtr_security_two_factor.event.two_factor_authentication_form_event import (
    TwoFactorAuthenticationFormEvent,
)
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

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

    from ._preparation_asks import AskedPreparation

__all__ = [
    "FORM_PRIORITY",
    "PRIORITY",
    "prepare_two_factor_provider",
    "prepare_two_factor_provider_for_the_form",
]

#: The priority the provider is prepared at, as the response is decided: above
#: the write-back of the token into its session (``0``) and the session's own
#: save (``-1000``), so the token the session keeps knows its provider was
#: prepared.
PRIORITY: Final = 16

#: The priority the provider is prepared at as the code form is announced:
#: after the step's own listener asking for it, at the dispatcher's default.
FORM_PRIORITY: Final = -16

#: The lowest status of a response telling the request failed.
_SERVER_ERROR: Final = 500


@as_event_listener(ResponseEvent, priority=PRIORITY)
async def prepare_two_factor_provider(
    event: ResponseEvent,
    provider_registry: Injected[TwoFactorProviderRegistry],
    token_storage: Injected[TokenStorageInterface],
) -> None:
    """Prepare the provider the request asked for, and record it prepared on the pending token.

    Nothing is asked of a request no moment of the second step asked a
    preparation of — nor of one whose code form already prepared it.

    Nor of a request answered with a server error — a failure nothing else
    answered included: preparing sends the user something, an email or a text
    message, and a request that failed sends nothing more. Holding it back
    loses nothing: the provider stays unprepared on the pending token the
    session keeps, and the code form prepares it whenever it is shown.
    """
    if event.status_code >= _SERVER_ERROR:
        return
    asked = take_asked_preparation(event.state)
    if asked is not None:
        request = event.request.with_attribute(SecurityRequestAttributes.STATE_BAG, event.state)
        await _prepare(asked, request, provider_registry, token_storage)


@as_event_listener(TwoFactorAuthenticationFormEvent, priority=FORM_PRIORITY)
async def prepare_two_factor_provider_for_the_form(
    event: TwoFactorAuthenticationFormEvent,
    provider_registry: Injected[TwoFactorProviderRegistry],
    token_storage: Injected[TokenStorageInterface],
) -> None:
    """Prepare the provider the code form asks a code of, before the page rendering it runs."""
    request = event.get_request()
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    if not isinstance(bag, MutableMapping):
        return
    asked = take_asked_preparation(cast("MutableMapping[str, object]", bag))
    if asked is not None:
        await _prepare(asked, request, provider_registry, token_storage)


async def _prepare(
    asked: AskedPreparation,
    request: ServerRequestInterface,
    provider_registry: TwoFactorProviderRegistry,
    token_storage: TokenStorageInterface,
) -> None:
    """Prepare the provider ``asked`` names, once per pending sign-in, and record it so.

    A provider already prepared for the pending sign-in is not prepared
    again: asking twice sends nothing twice. A pending sign-in gone from the
    storage — a logout, the sign-in finished — prepares nothing, and neither
    does a provider the application no longer registers: its code would never
    be checked.

    A provider whose message could not be sent — the mailer refusing the
    email of a code — fails neither the response nor the sign-in: the page
    showing the form is told, through the session, that the code could not be
    sent, until one is; the user asks for it again from the form, or proves
    another factor. It is counted prepared all the same, so showing the form
    again does not ask a failing mailer again.

    Prepared once per pending sign-in, so what the session kept of an email
    before this one is an earlier sign-in's, and is forgotten.
    """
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
    session = parked_session_of(request)
    try:
        await provider.prepare_authentication(user, asked.realm)
    except AuthCodeNotSentError:
        if session is not None:
            await note_send_failed(session)
    else:
        if session is not None:
            await forget_send_notice(session)
    preparation_recorder.set_two_factor_provider_prepared(firewall_name, provider_name)
