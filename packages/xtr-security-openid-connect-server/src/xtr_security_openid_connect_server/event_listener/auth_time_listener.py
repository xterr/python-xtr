"""Records, on a sign-in's request, when and how the end-user last signed in."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

# The dispatcher reads the listener's signature at runtime to find its event
# and to fill the security facade, the trust resolver, the clock and the
# request's demand from the container, so all five stay importable here.
from xtr_clock import ClockInterface  # noqa: TC002
from xtr_dependency_injection import Injected  # noqa: TC002
from xtr_event_dispatcher import as_event_listener
from xtr_security import Security  # noqa: TC002
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.authentication.authentication_trust_resolver_interface import (  # noqa: TC002
    AuthenticationTrustResolverInterface,
)
from xtr_security_oauth2_server.event.authorization_request_resolve_event import (  # noqa: TC002
    AuthorizationRequestResolveEvent,
)
from xtr_security_oauth2_server.oauth2_events import OAuth2Events

from xtr_security_openid_connect_server._authentication_method_kinds import (
    proves_several_factors,
)
from xtr_security_openid_connect_server._sign_in_standing import (
    SignInStanding,
    sign_in_standing_of,
)
from xtr_security_openid_connect_server.re_authentication_demand import (  # noqa: TC001
    ReAuthenticationDemand,
)
from xtr_security_openid_connect_server.request_types.open_id_authorization_request import (
    OpenIdAuthorizationRequest,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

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
    clock: Injected[ClockInterface],
    re_authentication_demand: Injected[ReAuthenticationDemand],
) -> None:
    """Record when and how the end-user signed in on the request, if it is a sign-in.

    Every interactive login records the moment it proved a credential on the
    firewall's token, and a re-login adds a newer one, so the newest proof is
    the sign-in the ID token reports. A token proving nothing — a remembered
    login, which shows no credential — leaves the time unknown, and the ID
    token then states none.

    How they signed in is the methods those proofs name, which the ID token
    lists as ``amr``: every one but the unspecified ``*``; when the request
    carried a ``max_age``, only those proven within it of ``clock``'s now,
    since one proven at an earlier sign-in and carried over is no part of the
    sign-in the client accepts; and ``mfa`` beside them when they prove
    factors of two kinds — something known, held or inherent.

    A request returning from a fresh sign-in the client demanded — its
    ``re_authentication_demand`` says when it was demanded — reads only the
    proofs made after it, for the time and the methods alike: a method proven
    at an earlier sign-in, and carried over to the token by the one demanded,
    was no part of it, and listed beside a password typed again it would pass
    for a second factor proven again. Proofs are whole seconds, so one made
    the second the demand was made may have come before it, and is left out.
    The prompt step sends an end-user returning without having signed in
    since back to sign in, so a demanded sign-in has a proof to read.

    Only a signed-in end-user has a sign-in time and methods: one fully
    authenticated, or remembered, as the trust resolver reads the token. A
    sign-in still in progress — authenticated, with a step still to take —
    has proven something without signing anyone in, so both stay unknown.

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
    proofs = token.get_authentication_proofs()
    demanded_at = re_authentication_demand.get_asked_at()
    if demanded_at is not None:
        proofs = {method: at for method, at in proofs.items() if at > demanded_at}
    request.set_auth_time(max(proofs.values(), default=None))
    max_age = request.get_max_age()
    proven_since = None if max_age is None else int(clock.now().timestamp()) - max_age
    request.set_amr(_authentication_methods(proofs, proven_since))


def _authentication_methods(proofs: Mapping[str, int], proven_since: int | None) -> tuple[str, ...]:
    """Return the methods the ID token states the sign-in was made with, sorted.

    Every method the token holds a proof of, but the unspecified one, which
    names nothing a client could read. When the request bounded the sign-in's
    age, only the methods proven since ``proven_since``: one proven at an
    earlier sign-in, and carried over, is no part of the sign-in the client
    accepts. And ``mfa`` beside them when they prove factors of two kinds.
    """
    methods = {
        method
        for method, proven_at in proofs.items()
        if method != AuthenticationMethod.UNSPECIFIED
        and (proven_since is None or proven_at >= proven_since)
    }
    if proves_several_factors(methods):
        methods.add(AuthenticationMethod.MULTIPLE_FACTORS)
    return tuple(sorted(methods))
