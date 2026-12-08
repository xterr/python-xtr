"""The chain step deciding, at the authorization endpoint, whether the end-user signs in again."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Final, final, override
from urllib.parse import parse_qsl, urlencode

# Every name the constructor below reads is imported at runtime: the container
# evaluates those annotations when it builds this step.
from xtr_clock import ClockInterface, SystemClock
from xtr_http_kernel.bridge import Response as FrameworkResponse
from xtr_http_kernel.bridge import (
    StarletteHttpFactoryInterface,
)
from xtr_http_message_contracts.factory import (
    ResponseFactoryInterface,  # noqa: TC002 -- read by the container at runtime
)
from xtr_security_core.authentication.authentication_trust_resolver_interface import (
    AuthenticationTrustResolverInterface,  # noqa: TC002 -- read by the container at runtime
)
from xtr_security_core.authentication.token.storage.token_storage_interface import (
    TokenStorageInterface,  # noqa: TC002 -- read by the container at runtime
)
from xtr_security_http import SecurityRequestAttributes, parked_session_of
from xtr_security_http.firewall import AbstractListener
from xtr_security_http.http_utils import (
    HttpUtils,  # noqa: TC002 -- read by the container at runtime
)
from xtr_security_http.util.target_path import save_target_path
from xtr_security_oauth2_server.posted_form_as_query import posted_form_as_query
from xtr_security_oauth2_server_core.authorization_server import (
    AuthorizationServer,  # noqa: TC002 -- read by the container at runtime
)
from xtr_security_oauth2_server_core.exception.oauth_server_error import OAuthServerError

from xtr_security_openid_connect_server._sign_in_standing import (
    SignInStanding,
    sign_in_standing_of,
)
from xtr_security_openid_connect_server.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_openid_connect_server.prompt import (
    RE_AUTHENTICATION_MAX_AGE,
    RE_AUTHENTICATION_PROMPT_LOGIN,
    login_required,
)
from xtr_security_openid_connect_server.re_authentication_demand import (
    ReAuthenticationDemand,  # noqa: TC001 -- read by the container at runtime
)
from xtr_security_openid_connect_server.request_types.open_id_authorization_request import (
    OpenIdAuthorizationRequest,
)

from ._demanded_sign_in import DemandedSignIn, forget_demand, keep_demand, kept_demand

if TYPE_CHECKING:
    from xtr_http_foundation import Session
    from xtr_http_kernel.event.request_event import RequestEvent
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface

__all__ = ["OpenIdPromptListener"]

#: Where the step runs in the chain: after the steps that restore and
#: establish the token, at ``0``, and before access control, at ``-255``, which
#: would send an anonymous request to the login page before ``prompt=none``
#: could be answered.
_PROMPT_PRIORITY: Final = -200

#: The parameters this step decides on; a request carrying neither is left to
#: the authorization endpoint.
_DECIDED_BY: Final[frozenset[str]] = frozenset({"prompt", "max_age"})

_PROMPT: Final = "prompt"
_NONE: Final = "none"
_LOGIN: Final = "login"
_MAX_AGE: Final = "max_age"

#: The method a consent form posts the request back with.
_POST: Final = "POST"

#: Where the two settings the refusal below names are written.
_SECURITY_CONFIG_FILE: Final = "<app>/config/packages/security.py"
_CONFIG_FILE: Final = "<app>/config/packages/openid_connect_server.py"


@final
class OpenIdPromptListener(AbstractListener):
    """Decides whether a sign-in asked for may go on as the end-user stands.

    A step of the login firewall's chain, on the authorization endpoint. A
    client may ask that the end-user be shown nothing (``prompt=none``), that
    they sign in again (``prompt=login``), or that their sign-in be no older
    than ``max_age`` seconds. Each is decided here, before the endpoint runs:
    the endpoint refuses a request nobody is signed in on, which is exactly the
    request ``prompt=none`` has to be answered for.

    Where the end-user stands is read off the firewall's token through the
    trust resolver: signed in when fully authenticated or remembered, a
    sign-in still in progress when authenticated short of that — a second
    step still to take, say — and nobody otherwise. Only a signed-in end-user
    is one ``prompt=none`` may go on for: nobody, a sign-in in progress and a
    sign-in too old are all refused with ``login_required``, delivered to the
    client.

    A sign-in that has to be made again sends the end-user to the login page,
    keeping the request in their session to return to — with ``login`` taken
    out of ``prompt``, so the return trip goes on to the code instead of
    asking again. When the client demanded it — ``prompt=login``, or a
    sign-in older than ``max_age`` — the session is marked with the
    re-authentication attribute as well, so the login knows a fresh sign-in
    was asked for; and a sign-in still in progress is abandoned, because
    finishing it would not be the sign-in asked for. Otherwise a sign-in in
    progress goes on to the steps after this one, which finish it and come
    back here, where its age is decided again.

    A sign-in the client demanded is kept in the session too, with the
    request to return to and the moment it was demanded. The request coming
    back — and a consent form posting it back — carries that moment on the
    request's :class:`~xtr_security_openid_connect_server.ReAuthenticationDemand`,
    so the ID token states only the methods proven since: one proven at an
    earlier sign-in and carried over to the token is no part of this one.
    Coming back without having signed in since, the end-user is sent to sign
    in again: the sign-in demanded is still owed. Only a proof made after the
    second the demand was made counts as a sign-in since: proofs are whole
    seconds, and one made in that very second may have come before it.

    Once honoured, the demand is kept only for the consent form posting the
    request back, and forgotten when it does; the request made again, rather
    than posted back, is a request of its own.

    A request the authorization server refuses outright is answered as the
    endpoint answers it: at the redirect URI only when it was validated, as a
    plain document otherwise.

    A request posted as a form is read as the endpoint reads it, its form as
    its query, so ``prompt`` and ``max_age`` are decided whichever way the
    request came, and the request kept to return to is the one the form
    carried, as the ``GET`` the return trip makes.

    The request is kept in the session of the login firewall, so that firewall
    must keep one; a stateless one is refused, by name, when a re-login is
    first asked of it.
    """

    __slots__ = (
        "_authorization_server",
        "_authorize_path",
        "_bridge",
        "_clock",
        "_http_utils",
        "_login_firewall",
        "_login_path",
        "_re_authentication_demand",
        "_response_factory",
        "_token_storage",
        "_trust_resolver",
    )

    def __init__(  # noqa: PLR0913 -- one step built from the parts it answers through and three settings
        self,
        token_storage: TokenStorageInterface,
        authorization_server: AuthorizationServer,
        http_utils: HttpUtils,
        response_factory: ResponseFactoryInterface,
        bridge: StarletteHttpFactoryInterface,
        *,
        trust_resolver: AuthenticationTrustResolverInterface,
        re_authentication_demand: ReAuthenticationDemand,
        login_path: str,
        login_firewall: str,
        authorize_path: str,
        clock: ClockInterface | None = None,
    ) -> None:
        """Build the step over the request's token and the authorization server.

        Args:
            token_storage: The request's token storage, holding who is signed
                in once the chain's earlier steps have run.
            authorization_server: Reads the authorization request, refusing
                it as the authorization endpoint would.
            http_utils: Matches the request's path and builds the redirect to
                the login page.
            response_factory: Builds the response a refusal is written on.
            bridge: Turns a message response into one the lifecycle's event
                accepts.
            trust_resolver: Reads where the end-user behind the token stands:
                signed in, a sign-in still in progress, or nobody.
            re_authentication_demand: The request's own, told when the fresh
                sign-in it returns from was demanded.
            login_path: Where an end-user asked to sign in again is sent.
            login_firewall: The firewall signing them in there, whose session
                keeps the request to return to.
            authorize_path: Where the authorization endpoint is served.
            clock: What a sign-in's age is measured against; the system clock
                when left out.
        """
        self._token_storage = token_storage
        self._authorization_server = authorization_server
        self._http_utils = http_utils
        self._response_factory = response_factory
        self._bridge = bridge
        self._trust_resolver = trust_resolver
        self._re_authentication_demand = re_authentication_demand
        self._login_path = login_path
        self._login_firewall = login_firewall
        self._authorize_path = authorize_path
        self._clock: ClockInterface = SystemClock() if clock is None else clock

    @override
    async def supports(self, request: ServerRequestInterface) -> bool:
        """Answer whether ``request`` is for the authorization endpoint."""
        return self._http_utils.check_request_path(request, self._authorize_path)

    @override
    async def authenticate(self, request_event: RequestEvent) -> None:
        """Let the request go on, refuse it, or send the end-user to sign in again.

        Raises:
            InvalidConfigurationError: When a re-login is needed and the login
                firewall keeps no session to return from it with.
        """
        try:
            request = await posted_form_as_query(request_event.request)
            if await self._still_owed(request_event, request):
                return
            query = parse_qsl(request.get_uri().get_query(), keep_blank_values=True)
            if not any(name in _DECIDED_BY for name, _ in query):
                return
            authorization_request = await self._authorization_server.validate_authorization_request(
                request
            )
            if isinstance(authorization_request, OpenIdAuthorizationRequest):
                await self._decide(request_event, authorization_request, query)
        except OAuthServerError as error:
            await self._answer(request_event, await self._refusal(error))

    async def _still_owed(
        self,
        request_event: RequestEvent,
        request: ServerRequestInterface,
    ) -> bool:
        """Note the demanded sign-in ``request`` returns from; tell whether it is still owed.

        The request kept for the way back from a fresh sign-in the client
        demanded — and a consent form posting it back — is told by the demand
        the session keeps. When the end-user signed in since it was made, it
        is honoured. When they did not — back on the request kept without
        signing in again — the sign-in is still owed, and they are sent to
        make it.
        """
        session = _session_of(request_event)
        if session is None:
            return False
        demand = await kept_demand(session)
        if demand is None or not demand.is_returned_to_by(request):
            return False
        if not demand.honoured and not _proven_since(
            self._token_storage.get_token(), demand.asked_at
        ):
            await self._redirect_to_login(request_event, session, demand.target, demand.reason)
            return True
        await self._honour(session, demand, posted_back=request.get_method() == _POST)
        return False

    async def _honour(self, session: Session, demand: DemandedSignIn, *, posted_back: bool) -> None:
        """Record ``demand`` on the request's demand, and keep it only as long as it is owed.

        The request kept, first reached since the sign-in, carries the demand,
        which stays kept, marked honoured, for the consent form that may post
        it back. That form carries it too, and ends it. The request reached
        again once honoured, rather than posted back, is a plain request: it
        carries nothing, and the demand is forgotten.
        """
        if demand.honoured and not posted_back:
            await forget_demand(session)
            return
        self._re_authentication_demand.set_asked_at(demand.asked_at)
        if posted_back:
            await forget_demand(session)
        else:
            await keep_demand(session, replace(demand, honoured=True))

    async def _decide(
        self,
        request_event: RequestEvent,
        authorization_request: OpenIdAuthorizationRequest,
        query: list[tuple[str, str]],
    ) -> None:
        """Act on what ``authorization_request`` asks of the end-user's sign-in.

        ``prompt=none`` goes on only for a signed-in end-user whose sign-in is
        no older than ``max_age``. ``prompt=login`` always sends the end-user
        to sign in again. Otherwise nobody is sent to sign in, and a sign-in —
        made or still in progress — older than ``max_age`` is made again.
        ``max_age=0`` asks what ``prompt=login`` asks, as OpenID Connect
        Core's errata reads it: no sign-in is ever recent enough for it.

        Raises:
            OAuthServerError: ``login_required`` for ``prompt=none`` when the
                end-user would have to sign in, or finish signing in.
        """
        prompt = authorization_request.get_prompt()
        max_age = authorization_request.get_max_age()
        if max_age == 0:
            prompt |= {_LOGIN}
        token = self._token_storage.get_token()
        standing = sign_in_standing_of(self._trust_resolver, token)
        recent = self._is_within(token, max_age)
        if _NONE in prompt:
            if standing is not SignInStanding.SIGNED_IN or not recent:
                raise login_required(
                    authorization_request.get_redirect_uri(),
                    authorization_request.get_state(),
                )
            return
        if _LOGIN in prompt:
            re_authentication_attribute = RE_AUTHENTICATION_PROMPT_LOGIN
        elif standing is SignInStanding.NOBODY:
            re_authentication_attribute = None
        elif recent:
            return
        else:
            re_authentication_attribute = RE_AUTHENTICATION_MAX_AGE
        if standing is SignInStanding.IN_PROGRESS:
            # The sign-in asked for starts from its first step: a pending one,
            # finished, would let an older proof stand in for a fresh one.
            self._token_storage.set_token(None)
        await self._send_to_login(request_event, query, prompt, re_authentication_attribute)

    def _is_within(self, token: TokenInterface | None, max_age: int | None) -> bool:
        """Tell whether the sign-in ``token`` stands for is no older than ``max_age``.

        The newest proof on the token is when the sign-in was made — for one
        still in progress, the proof it holds so far. A token proving nothing
        — a remembered login — has no known sign-in time, so it is never
        recent enough for a ``max_age``; with none asked, any sign-in is,
        and with ``0``, none is.
        """
        if max_age is None:
            return True
        if token is None or max_age == 0:
            return False
        signed_in_at = max(token.get_authentication_proofs().values(), default=None)
        if signed_in_at is None:
            return False

        return int(self._clock.now().timestamp()) - signed_in_at <= max_age

    async def _send_to_login(
        self,
        request_event: RequestEvent,
        query: list[tuple[str, str]],
        prompt: frozenset[str],
        re_authentication_attribute: str | None,
    ) -> None:
        """Keep the request to return to, without ``login``, and send the end-user to sign in.

        A ``max_age`` of ``0`` is left out of the request kept, as ``login``
        is: it asked for this very sign-in, and the return trip goes on to the
        code instead of asking again.

        A sign-in the client demanded be made afresh is marked in the session
        under the re-authentication attribute, holding
        ``re_authentication_attribute``: whatever runs during the login reads
        it, and the login removes it once it succeeds. The session keeps the
        demand too — the request to return to, and when it was demanded.

        Raises:
            InvalidConfigurationError: When the request has no session parked,
                because the login firewall is stateless.
        """
        session = _session_of(request_event)
        if session is None:
            raise InvalidConfigurationError(
                f'The firewall "{self._login_firewall}" keeps no session, so the authorization '
                "request has nowhere to wait while the end-user signs in again. Set "
                f"stateless=False on it in {_SECURITY_CONFIG_FILE}, or name the stateful "
                f"firewall signing end-users in at {self._login_path} in login_firewall in "
                f"{_CONFIG_FILE}.",
            )
        kept = [
            (name, value)
            for name, value in query
            if name != _PROMPT and not (name == _MAX_AGE and _is_zero(value))
        ]
        remaining = prompt - {_LOGIN}
        if remaining:
            kept.append((_PROMPT, " ".join(sorted(remaining))))
        target = f"{request_event.request.get_uri().get_path()}?{urlencode(kept)}"
        if re_authentication_attribute is not None:
            asked_at = int(self._clock.now().timestamp())
            await keep_demand(
                session,
                DemandedSignIn(target, asked_at, re_authentication_attribute),
            )
        await self._redirect_to_login(request_event, session, target, re_authentication_attribute)

    async def _redirect_to_login(
        self,
        request_event: RequestEvent,
        session: Session,
        target: str,
        re_authentication_attribute: str | None,
    ) -> None:
        """Keep ``target`` to return to, mark the session when told to, and send to sign in."""
        await save_target_path(session, self._login_firewall, target)
        if re_authentication_attribute is not None:
            await session.set(
                SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE,
                re_authentication_attribute,
            )
        await self._answer(
            request_event,
            self._http_utils.create_redirect_response(request_event.request, self._login_path),
        )

    async def _refusal(self, error: OAuthServerError) -> ResponseInterface:
        """Return ``error`` answered as the authorization endpoint answers a refusal."""
        # Named as the endpoint names its own (RFC 9207): a relying party told
        # the provider sends ``iss`` refuses a callback without it.
        error.carry_issuer(self._authorization_server.get_issuer())
        redirect_uri = error.get_redirect_uri() or ""

        return await error.generate_http_response(
            self._response_factory.create_response(),
            use_fragment="#" in redirect_uri,
        )

    async def _answer(self, request_event: RequestEvent, response: ResponseInterface) -> None:
        """Set ``response`` on ``request_event`` as what the lifecycle can send.

        The kernel's own response is set as it is; a pure message is converted
        through the bridge first.
        """
        if isinstance(response, FrameworkResponse):
            request_event.set_response(response)
            return
        request_event.set_response(await self._bridge.create_response(response))

    @staticmethod
    @override
    def get_priority() -> int:
        """Return the step's position: after the token is known, before access control."""
        return _PROMPT_PRIORITY

    @override
    def __repr__(self) -> str:
        """Name the type; what it holds says nothing a reader needs."""
        return f"{type(self).__name__}()"


def _is_zero(max_age: str) -> bool:
    """Tell whether the ``max_age`` a query carries is zero, written however."""
    return max_age.strip().isdigit() and int(max_age) == 0


def _session_of(request_event: RequestEvent) -> Session | None:
    """Return the session the chain parked for ``request_event``, or ``None`` on a stateless one.

    Only the request the step is handed carries the request's state bag; the
    session the chain parked is reached through it.
    """
    request = request_event.request
    return parked_session_of(
        request.with_attribute(SecurityRequestAttributes.STATE_BAG, request_event.state),
    )


def _proven_since(token: TokenInterface | None, asked_at: int) -> bool:
    """Tell whether ``token`` holds a proof made after ``asked_at``: a sign-in since.

    Proofs are whole seconds, so one made the second the demand was asked at
    may have come before it, and counts for none.
    """
    return token is not None and any(
        proven_at > asked_at for proven_at in token.get_authentication_proofs().values()
    )
