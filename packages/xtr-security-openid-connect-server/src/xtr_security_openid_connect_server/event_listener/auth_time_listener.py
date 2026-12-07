"""Records, on a sign-in's request, when the end-user last signed in."""

from __future__ import annotations

from typing import Final

# The dispatcher reads the listener's signature at runtime to find its event
# and to fill the security facade and the trust resolver from the container,
# so all three stay importable here.
from xtr_dependency_injection import Injected  # noqa: TC002
from xtr_event_dispatcher import as_event_listener
from xtr_security import Security  # noqa: TC002
from xtr_security_core.authentication.authentication_trust_resolver_interface import (  # noqa: TC002
    AuthenticationTrustResolverInterface,
)
from xtr_security_oauth2_server.event.authorization_request_resolve_event import (  # noqa: TC002
    AuthorizationRequestResolveEvent,
)
from xtr_security_oauth2_server.oauth2_events import OAuth2Events

from xtr_security_openid_connect_server._sign_in_standing import (
    SignInStanding,
    sign_in_standing_of,
)
from xtr_security_openid_connect_server.request_types.open_id_authorization_request import (
    OpenIdAuthorizationRequest,
)

__all__ = ["AUTH_TIME_LISTENER_PRIORITY", "stamp_auth_time"]

#: The priority the sign-in time is recorded at. A consent listener decides the
#: request and stops the listeners after it, so this one has to run first: a
#: consent listener runs at a lower priority — the default ``0`` does.
AUTH_TIME_LISTENER_PRIORITY: Final = 2048


@as_event_listener(OAuth2Events.AUTHORIZATION_REQUEST_RESOLVE, priority=AUTH_TIME_LISTENER_PRIORITY)
async def stamp_auth_time(
    event: AuthorizationRequestResolveEvent,
    security: Injected[Security],
    trust_resolver: Injected[AuthenticationTrustResolverInterface],
) -> None:
    """Record when the end-user signed in on the request, if it is a sign-in.

    Every interactive login records the moment it proved a credential on the
    firewall's token, and a re-login adds a newer one, so the newest proof is
    the sign-in the ID token reports. A token proving nothing — a remembered
    login, which shows no credential — leaves the time unknown, and the ID
    token then states none.

    Only a signed-in end-user has a sign-in time: one fully authenticated, or
    remembered, as the trust resolver reads the token. A sign-in still in
    progress — authenticated, with a step still to take — has proven
    something without signing anyone in, so the time stays unknown.

    The facade is scoped to the request, so it is filled on every call, from
    the unit of work the authorization request arrived in. The listener only
    reads: the consent decision is left to the listeners after it.
    """
    request = event.get_authorization_request()
    if not isinstance(request, OpenIdAuthorizationRequest):
        return
    token = security.get_token()
    if token is None or sign_in_standing_of(trust_resolver, token) is not SignInStanding.SIGNED_IN:
        return
    request.set_auth_time(max(token.get_authentication_proofs().values(), default=None))
