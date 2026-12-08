"""The authenticator of the second step: a code submitted for a pending sign-in."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final, override

from xtr_clock import SystemClock
from xtr_security_core.exception import AuthenticationServiceError
from xtr_security_http.authenticator.abstract_authenticator import AbstractAuthenticator
from xtr_security_http.authenticator.debug.unsupported_reasons import UnsupportedReasons
from xtr_security_http.authenticator.interactive_authenticator_interface import (
    InteractiveAuthenticatorInterface,
)
from xtr_security_http.authenticator.passport.badge.csrf_token_badge import CsrfTokenBadge
from xtr_security_http.authenticator.passport.badge.remember_me_badge import RememberMeBadge
from xtr_security_http.authenticator.passport.badge.user_badge import UserBadge
from xtr_security_http.authenticator.passport.passport import Passport
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from xtr_security_two_factor._pending_sign_in import drop_if_expired, pending_sign_in
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)
from xtr_security_two_factor.event.two_factor_authentication_attempt_event import (
    TwoFactorAuthenticationAttemptEvent,
)
from xtr_security_two_factor.event.two_factor_authentication_complete_event import (
    TwoFactorAuthenticationCompleteEvent,
)
from xtr_security_two_factor.event.two_factor_authentication_failure_event import (
    TwoFactorAuthenticationFailureEvent,
)
from xtr_security_two_factor.event.two_factor_authentication_required_event import (
    TwoFactorAuthenticationRequiredEvent,
)
from xtr_security_two_factor.event.two_factor_authentication_success_event import (
    TwoFactorAuthenticationSuccessEvent,
)

from ._submitted_parameters import submitted_flag, submitted_value
from .passport.badge.trusted_device_badge import TrustedDeviceBadge
from .passport.credentials.two_factor_code_credentials import TwoFactorCodeCredentials

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.storage.token_storage_interface import (
        TokenStorageInterface,
    )
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.exception import AuthenticationError
    from xtr_security_core.user.user_interface import UserInterface
    from xtr_security_http.authentication.authentication_failure_handler_interface import (
        AuthenticationFailureHandlerInterface,
    )
    from xtr_security_http.authentication.authentication_success_handler_interface import (
        AuthenticationSuccessHandlerInterface,
    )
    from xtr_security_http.http_utils import HttpUtils

    from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
        AuthenticationRequiredHandlerInterface,
    )

__all__ = ["TwoFactorAuthenticator"]


@final
class TwoFactorAuthenticator(AbstractAuthenticator, InteractiveAuthenticatorInterface):
    """Checks a code submitted for a pending sign-in, and completes the sign-in it proves.

    The code form is submitted to the check path — by a POST there, unless
    told otherwise. The pending sign-in is the one the storage holds: begun
    on this firewall, or on one sharing its security context and running the
    same step. A submission with none to prove is refused as the machinery
    failing rather than the user — a firewall whose rules open the check path
    to pending sign-ins alone lets no such request through. A pending sign-in
    that outlived its lifetime is dropped from the
    storage, and the submission refused: the sign-in starts again from its
    first factor. The passport names the pending sign-in's user and loads that very
    user, carries the code, asks again for the remember-me cookie the first
    factor's login asked for and the step held back, and carries the form's
    forgery token when the form has one. Where users may trust a browser, it
    carries a :class:`~xtr_security_two_factor.authenticator.passport.badge.TrustedDeviceBadge`
    when the form asked to trust it — or, with ``remember_me_sets_trusted``,
    when the first factor's login asked to be remembered. The listeners of
    the passport check prove the code with the provider asked for now.

    Once the code is proven, the token is the first factor's — or, when the
    user proves every factor they enrolled and another is still owed, the
    same pending token, asking for the next. The provider the code proved is
    recorded on the pending token, and the first factor's token marked
    :attr:`~xtr_security_two_factor.authentication.token.two_factor_token_attributes.TwoFactorTokenAttributes.COMPLETE`,
    only once the whole login succeeded: a refusal after the code check — a
    forgery token nothing vouched for, an account the post-check refuses —
    leaves the provider owed and the token the pending sign-in still wraps
    unmarked. A code
    proving the step in place of the provider — a backup code — completes it
    whether or not the provider was prepared: nothing it sends first was ever
    needed. A finished sign-in is answered by the success handler, a code still owed by
    the required handler, a failure by the failure handler; every moment is
    announced on the dispatcher, naming the firewall.

    Built for one request: what a code proved is remembered until the login
    it proved succeeds.
    """

    __slots__ = (
        "_auth_code_parameter_name",
        "_authentication_required_handler",
        "_check_path",
        "_clock",
        "_csrf_parameter",
        "_csrf_token_id",
        "_enable_csrf",
        "_event_dispatcher",
        "_failure_handler",
        "_firewall_name",
        "_http_utils",
        "_multi_factor",
        "_pending_lifetime",
        "_post_only",
        "_proven",
        "_remember_me_sets_trusted",
        "_success_handler",
        "_token_storage",
        "_trusted_devices",
        "_trusted_parameter_name",
    )

    def __init__(  # noqa: PLR0913 -- the request's storage, the three answers and the form's settings, each read on its own
        self,
        token_storage: TokenStorageInterface,
        event_dispatcher: EventDispatcherInterface,
        http_utils: HttpUtils,
        *,
        success_handler: AuthenticationSuccessHandlerInterface,
        failure_handler: AuthenticationFailureHandlerInterface,
        authentication_required_handler: AuthenticationRequiredHandlerInterface,
        firewall_name: str,
        check_path: str,
        post_only: bool,
        auth_code_parameter_name: str,
        multi_factor: bool,
        pending_lifetime: int,
        enable_csrf: bool,
        csrf_parameter: str,
        csrf_token_id: str,
        trusted_devices: bool = False,
        trusted_parameter_name: str = "_trusted",
        remember_me_sets_trusted: bool = False,
        clock: ClockInterface | None = None,
    ) -> None:
        """Record the storage, the dispatcher, the answers and the form's settings.

        Args:
            token_storage: The storage of the request, holding the pending
                sign-in.
            event_dispatcher: Where every moment of the step is announced.
            http_utils: Matches the check path.
            success_handler: Answers a finished sign-in.
            failure_handler: Answers a code that failed.
            authentication_required_handler: Answers a sign-in still owing a
                code.
            firewall_name: The firewall the step runs on.
            check_path: The path the code form is submitted to.
            post_only: Whether only a POST to the check path is a submission.
            auth_code_parameter_name: The field the form carries the code under.
            multi_factor: Whether the user proves every factor they enrolled,
                rather than any one.
            pending_lifetime: How many seconds a pending sign-in lasts.
            enable_csrf: Whether the form carries a forgery token.
            csrf_parameter: The field the form carries the forgery token under.
            csrf_token_id: The id the forgery token is stored under.
            trusted_devices: Whether users may trust a browser to skip the
                second step.
            trusted_parameter_name: The field the form carries the wish to
                trust the browser under.
            remember_me_sets_trusted: Whether a login asking to be remembered
                asks to trust the browser too.
            clock: The reader of the current instant a pending sign-in's age
                is measured against; the system clock when left out.
        """
        self._token_storage = token_storage
        self._event_dispatcher = event_dispatcher
        self._http_utils = http_utils
        self._success_handler = success_handler
        self._failure_handler = failure_handler
        self._authentication_required_handler = authentication_required_handler
        self._firewall_name = firewall_name
        self._check_path = check_path
        self._post_only = post_only
        self._auth_code_parameter_name = auth_code_parameter_name
        self._multi_factor = multi_factor
        self._pending_lifetime = pending_lifetime
        self._enable_csrf = enable_csrf
        self._csrf_parameter = csrf_parameter
        self._csrf_token_id = csrf_token_id
        self._trusted_devices = trusted_devices
        self._trusted_parameter_name = trusted_parameter_name
        self._remember_me_sets_trusted = remember_me_sets_trusted
        self._clock: ClockInterface = clock if clock is not None else SystemClock()
        self._proven: _ProvenCode | None = None

    @override
    def supports(self, request: ServerRequestInterface) -> bool:
        """Handle the request only when it is a submission of the code form.

        The method is weighed when only a POST is one, and the path must be
        the check path; anything else says why when the tooling is listening.
        """
        reasons = request.get_attribute(SecurityRequestAttributes.UNSUPPORTED_REASONS)
        if self._post_only and request.get_method() != "POST":
            if isinstance(reasons, UnsupportedReasons):
                reasons.add(
                    f'the request method is "{request.get_method()}", '
                    'and the "post_only" option requires POST',
                )
            return False
        if not self._http_utils.check_request_path(request, self._check_path):
            if isinstance(reasons, UnsupportedReasons):
                reasons.add(
                    f'the request path "{request.get_uri().get_path()}" does not match '
                    f'the "check_path" option "{self._check_path}"',
                )
            return False
        return True

    @override
    async def authenticate(self, request: ServerRequestInterface) -> Passport:
        """Read the submission into a passport proving the pending sign-in's user.

        A code missing, or not text at all, is read as the empty string: a code
        no provider accepts, so it fails as a wrong one.

        Raises:
            AuthenticationServiceError: When the storage holds no pending
                sign-in to prove.
            ExpiredTwoFactorAuthenticationError: When the pending sign-in
                outlived its lifetime; it is dropped from the storage.
        """
        pending = pending_sign_in(self._token_storage)
        if pending is None:
            raise AuthenticationServiceError(
                "A two-factor code was submitted, but no two-factor authentication is in "
                f'progress on the firewall "{self._firewall_name}".',
            )
        drop_if_expired(
            self._token_storage,
            pending,
            pending_lifetime=self._pending_lifetime,
            clock=self._clock,
            firewall_name=self._firewall_name,
        )
        _ = await self._event_dispatcher.dispatch(
            TwoFactorAuthenticationAttemptEvent(request, pending, self._firewall_name),
        )
        code = await submitted_value(
            request,
            self._auth_code_parameter_name,
            post_only=self._post_only,
        )

        def pending_user(identifier: str) -> UserInterface | None:
            # The pending sign-in's user is the one to prove — reloaded for this
            # request by the firewall — never one the identifier would load.
            del identifier
            return pending.get_user()

        passport = Passport(
            UserBadge(pending.get_user_identifier(), pending_user),
            TwoFactorCodeCredentials(pending, code if code is not None else ""),
        )
        if pending.has_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME):
            _ = passport.add_badge(RememberMeBadge().enable())
        if self._trusted_devices and await self._asks_to_trust(request, pending):
            _ = passport.add_badge(TrustedDeviceBadge())
        if self._enable_csrf:
            csrf_token = await submitted_value(
                request,
                self._csrf_parameter,
                post_only=self._post_only,
            )
            _ = passport.add_badge(CsrfTokenBadge(self._csrf_token_id, csrf_token))
        return passport

    @override
    async def create_token(self, passport: Passport, firewall_name: str) -> TokenInterface:
        """Return the first factor's token — or the pending one, still owed.

        Nothing is recorded yet, the login may still fail: a step proving
        every provider the user enrolled is complete when that provider is the
        last one pending, and the pending token the code was submitted for is
        remembered, so the success records the provider on it and marks the
        first factor's token complete.

        Raises:
            AuthenticationServiceError: When the passport carries no code: it
                was not built by this authenticator.
        """
        del firewall_name
        credentials = passport.get_badge(TwoFactorCodeCredentials)
        if credentials is None:
            raise AuthenticationServiceError(
                "The passport carries no two-factor code: the second step's authenticator did "
                "not build it.",
            )
        pending = credentials.get_two_factor_token()
        token: TokenInterface = pending
        if not (self._multi_factor and len(pending.get_two_factor_providers()) > 1):
            token = pending.get_authenticated_token()
        self._proven = _ProvenCode(
            token,
            pending,
            in_place_of_the_provider=credentials.is_resolved_in_place_of_the_provider(),
        )
        return token

    @override
    async def on_authentication_success(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
        firewall_name: str,
    ) -> ResponseInterface | None:
        """Record the proven provider, mark a finished sign-in, then let a handler answer.

        The login succeeded, so the provider asked for now is the one the code
        proved: it is taken off the pending token the code was submitted for
        — the one still pending, which then asks for the next provider, or
        the one the finished sign-in's token was taken from, which is marked
        :attr:`~xtr_security_two_factor.authentication.token.two_factor_token_attributes.TwoFactorTokenAttributes.COMPLETE`.
        """
        _ = await self._event_dispatcher.dispatch(
            TwoFactorAuthenticationSuccessEvent(request, token, firewall_name),
        )
        proven, self._proven = self._proven, None
        if proven is not None and proven.token is token:
            _complete_current_provider(
                proven.pending,
                in_place_of_the_provider=proven.in_place_of_the_provider,
            )
        if isinstance(token, TwoFactorTokenInterface):
            _ = await self._event_dispatcher.dispatch(
                TwoFactorAuthenticationRequiredEvent(request, token, firewall_name),
            )
            return await self._authentication_required_handler.on_authentication_required(
                request,
                token,
            )
        if proven is not None and proven.token is token:
            token.set_attribute(TwoFactorTokenAttributes.COMPLETE, value=True)
        _ = await self._event_dispatcher.dispatch(
            TwoFactorAuthenticationCompleteEvent(request, token, firewall_name),
        )
        return await self._success_handler.on_authentication_success(request, token)

    @override
    async def on_authentication_failure(
        self,
        request: ServerRequestInterface,
        error: AuthenticationError,
    ) -> ResponseInterface:
        """Let the failure handler answer, then announce the failure of the pending sign-in.

        Announced after the answer, so a listener reads the outcome without
        changing it; a submission with no pending sign-in has none to announce.
        """
        response = await self._failure_handler.on_authentication_failure(request, error)
        pending = pending_sign_in(self._token_storage)
        if pending is not None:
            _ = await self._event_dispatcher.dispatch(
                TwoFactorAuthenticationFailureEvent(request, pending, self._firewall_name),
            )
        return response

    @override
    def is_interactive(self) -> bool:
        """Announce the sign-in as the user's own act: a code typed in by hand."""
        return True

    async def _asks_to_trust(
        self,
        request: ServerRequestInterface,
        pending: TwoFactorTokenInterface,
    ) -> bool:
        """Tell whether the submission asks to trust the browser.

        The form's own field says so, or — where a remembered login trusts
        the browser too — the first factor's login having asked to be
        remembered.
        """
        if self._remember_me_sets_trusted and pending.has_attribute(
            TwoFactorTokenAttributes.USE_REMEMBER_ME,
        ):
            return True
        return await submitted_flag(
            request,
            self._trusted_parameter_name,
            post_only=self._post_only,
        )


@final
@dataclass(frozen=True, slots=True)
class _ProvenCode:
    """What a code proved, kept from the token's creation to the login's success.

    Attributes:
        token: The token the authenticator handed back for it.
        pending: The pending token the code was submitted for.
        in_place_of_the_provider: Whether a code of its own kind — a backup
            code — proved the step, rather than the provider asked for now.
    """

    token: TokenInterface
    pending: TwoFactorTokenInterface
    in_place_of_the_provider: bool


def _complete_current_provider(
    pending: TwoFactorTokenInterface,
    *,
    in_place_of_the_provider: bool,
) -> None:
    """Take the provider ``pending`` asks for now off it: a login proved it.

    A code proving the step in place of the provider — a backup code — never
    went through the provider, so whatever the provider sends before its own
    check was never needed: it is counted prepared, then proven.
    """
    provider_name = pending.get_current_two_factor_provider()
    if provider_name is None:
        return
    if in_place_of_the_provider:
        pending.set_two_factor_provider_prepared(provider_name)
    pending.set_two_factor_provider_complete(provider_name)
