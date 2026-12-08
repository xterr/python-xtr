"""The firewall's step holding a pending sign-in to the paths of its second step."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import SystemClock
from xtr_http_kernel.bridge import Response as FrameworkResponse
from xtr_security_http.decorator.firewall_listener_order import FirewallListenerOrder
from xtr_security_http.firewall.abstract_listener import AbstractListener
from xtr_security_http.firewall.access_listener import AccessListener
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from xtr_security_two_factor._parked_sign_in import ParkedSignIn, park_sign_in
from xtr_security_two_factor._pending_sign_in import drop_if_expired, pending_sign_in
from xtr_security_two_factor.decorator.two_factor_form_context import TwoFactorFormContext
from xtr_security_two_factor.event.two_factor_authentication_form_event import (
    TwoFactorAuthenticationFormEvent,
)
from xtr_security_two_factor.event.two_factor_authentication_required_event import (
    TwoFactorAuthenticationRequiredEvent,
)
from xtr_security_two_factor.trusted_device._manager_provider import manager_provider

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from xtr_clock import ClockInterface
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_http_kernel.bridge import StarletteHttpFactoryInterface
    from xtr_http_kernel.event.request_event import RequestEvent
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.storage.token_storage_interface import (
        TokenStorageInterface,
    )
    from xtr_security_http.http_utils import HttpUtils

    from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
        AuthenticationRequiredHandlerInterface,
    )
    from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
        TwoFactorTokenInterface,
    )
    from xtr_security_two_factor.authorization.two_factor_access_decider import (
        TwoFactorAccessDecider,
    )
    from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
        TrustedDeviceManagerInterface,
    )

__all__ = ["PRIORITY", "TwoFactorAccessListener"]

#: Where the step runs in the chain: once the token is known and a sign-in
#: prompt had its say (-200), ahead of the access rules (-255), which would
#: answer a pending sign-in on a path it may not use yet with the login page
#: rather than with its code form.
PRIORITY: Final = -220


@final
@FirewallListenerOrder(before=AccessListener)
class TwoFactorAccessListener(AbstractListener):
    """Holds a pending sign-in to the paths of its second step.

    A step of the firewall's chain, taking part only while the storage holds
    a pending sign-in — one this firewall began, or one a firewall sharing
    its security context did, which the bundle allows only to a firewall
    running the same step: everywhere it is restored, a sign-in owing its
    second factor is held back. For such a request:

    - a pending sign-in that outlived its lifetime is dropped, and the sign-in
      starts again: the token is cleared and
      :class:`~xtr_security_two_factor.exception.expired_two_factor_authentication_error.ExpiredTwoFactorAuthenticationError`
      raised, which the firewall answers with its entry point — the login
      page, the path asked for kept to return to;
    - the check path goes on to the authenticator checking its code;
    - the code form's path goes on to the page rendering it, once the form is
      announced — the moment a provider sending its code first is prepared;
    - a path whose rule asks ``PUBLIC_ACCESS`` or
      ``IS_AUTHENTICATED_2FA_IN_PROGRESS`` alone, and the firewall's logout
      path, go on as they are;
    - any other path waits for the second factor — one asking
      ``IS_AUTHENTICATED`` too, which a pending sign-in satisfies, and one no
      rule names: the sign-in is announced as required, and the required
      handler answers — the code form, or a ``401`` naming the providers
      for a client speaking JSON.

    Whatever it lets through, the pending sign-in is parked on the request's
    state bag, with the form it is asked for a code on: the listener turning a
    later denial into the code form, and the page rendering that form, read it
    back from there. The form offers to trust the browser only where a manager
    of the trusted browsers is handed in, it lets the user trust one, and the
    code asked for is the last the sign-in owes — any one, unless every
    factor is proven in turn. The manager may be handed in as an async
    function building it, called only once a pending sign-in is there: the
    step is built for every request of the firewall, and one the manager
    cannot be built for — a secret left unset — must still serve the login
    page.

    Built per request: it reads the pending sign-in off the request's storage.
    """

    __slots__ = (
        "_access_decider",
        "_auth_code_parameter_name",
        "_auth_form_path",
        "_authentication_required_handler",
        "_bridge",
        "_check_path",
        "_clock",
        "_csrf_parameter",
        "_csrf_token_id",
        "_event_dispatcher",
        "_firewall_name",
        "_http_utils",
        "_logout_path",
        "_multi_factor",
        "_pending_lifetime",
        "_token_storage",
        "_trusted_device_manager_provider",
        "_trusted_parameter_name",
    )

    def __init__(  # noqa: PLR0913 -- the request's storage, the parts it answers through and the form's settings, each read on its own
        self,
        token_storage: TokenStorageInterface,
        access_decider: TwoFactorAccessDecider,
        authentication_required_handler: AuthenticationRequiredHandlerInterface,
        event_dispatcher: EventDispatcherInterface,
        *,
        http_utils: HttpUtils,
        bridge: StarletteHttpFactoryInterface,
        firewall_name: str,
        check_path: str,
        auth_form_path: str,
        pending_lifetime: int,
        auth_code_parameter_name: str,
        trusted_parameter_name: str,
        csrf_parameter: str,
        csrf_token_id: str | None,
        logout_path: str | None,
        multi_factor: bool = False,
        trusted_device_manager: TrustedDeviceManagerInterface
        | Callable[[], Awaitable[TrustedDeviceManagerInterface]]
        | None = None,
        clock: ClockInterface | None = None,
    ) -> None:
        """Record the storage, the parts the step answers through, and the form's settings.

        Args:
            token_storage: The storage of the request, holding the pending
                sign-in.
            access_decider: Tells which paths beside the step's check and form
                paths a pending sign-in may reach.
            authentication_required_handler: Answers a pending sign-in on a
                path that waits for the second factor.
            event_dispatcher: Where the form and a required sign-in are
                announced.
            http_utils: Matches the step's paths.
            bridge: Turns a handler's message response into one the
                lifecycle's event accepts.
            firewall_name: The firewall the step runs on.
            check_path: The path the code form is submitted to.
            auth_form_path: The path of the page the code form is rendered at.
            pending_lifetime: How many seconds a pending sign-in lasts.
            auth_code_parameter_name: The field the form carries the code under.
            trusted_parameter_name: The field the form carries the wish to
                trust the browser under.
            csrf_parameter: The field the form carries the forgery token under.
            csrf_token_id: The id the form's forgery token is minted under, or
                ``None`` when the form carries none.
            logout_path: The path the firewall logs out on, or ``None``.
            multi_factor: Whether the user proves every factor they enrolled,
                in turn, rather than any one.
            trusted_device_manager: Tells whether the user may trust the
                browser — or an async function building it, called only for
                a pending sign-in — or ``None`` where users may trust none.
            clock: The reader of the current instant a pending sign-in's age
                is measured against; the system clock when left out.
        """
        self._token_storage = token_storage
        self._access_decider = access_decider
        self._authentication_required_handler = authentication_required_handler
        self._event_dispatcher = event_dispatcher
        self._http_utils = http_utils
        self._bridge = bridge
        self._firewall_name = firewall_name
        self._check_path = check_path
        self._auth_form_path = auth_form_path
        self._pending_lifetime = pending_lifetime
        self._auth_code_parameter_name = auth_code_parameter_name
        self._trusted_parameter_name = trusted_parameter_name
        self._csrf_parameter = csrf_parameter
        self._csrf_token_id = csrf_token_id
        self._logout_path = logout_path
        self._multi_factor = multi_factor
        self._trusted_device_manager_provider = (
            manager_provider(trusted_device_manager) if trusted_device_manager is not None else None
        )
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    async def supports(self, request: ServerRequestInterface) -> bool:
        """Take part only while the storage holds a pending sign-in."""
        del request
        return pending_sign_in(self._token_storage) is not None

    @override
    async def authenticate(self, request_event: RequestEvent) -> None:
        """Let the request go on, announce its form, or send the pending sign-in to the form.

        Raises:
            ExpiredTwoFactorAuthenticationError: When the pending sign-in lasted
                its lifetime: the token is cleared, and the firewall's entry
                point starts the sign-in again.
        """
        token = pending_sign_in(self._token_storage)
        if token is None:
            return
        drop_if_expired(
            self._token_storage,
            token,
            pending_lifetime=self._pending_lifetime,
            clock=self._clock,
            firewall_name=self._firewall_name,
        )
        request = request_event.request.with_attribute(
            SecurityRequestAttributes.STATE_BAG,
            request_event.state,
        )
        park_sign_in(request_event.state, ParkedSignIn(token, await self._form_of(token, request)))
        if self._http_utils.check_request_path(request, self._check_path):
            return
        if self._http_utils.check_request_path(request, self._auth_form_path):
            _ = await self._event_dispatcher.dispatch(
                TwoFactorAuthenticationFormEvent(request, token, self._firewall_name),
            )
            return
        if await self._access_decider.is_accessible(request):
            return
        _ = await self._event_dispatcher.dispatch(
            TwoFactorAuthenticationRequiredEvent(request, token, self._firewall_name),
        )
        await self._answer(
            request_event,
            await self._authentication_required_handler.on_authentication_required(request, token),
        )

    @staticmethod
    @override
    def get_priority() -> int:
        """Return the step's position: once the token is known, before the access rules."""
        return PRIORITY

    async def _form_of(
        self,
        token: TwoFactorTokenInterface,
        request: ServerRequestInterface,
    ) -> TwoFactorFormContext:
        """Return the code form ``token`` is asked for a code on, the last error left out."""
        provider_name = token.get_current_two_factor_provider()
        return TwoFactorFormContext(
            firewall_name=self._firewall_name,
            provider_name=provider_name,
            other_provider_names=tuple(
                name for name in token.get_two_factor_providers() if name != provider_name
            ),
            auth_code_parameter_name=self._auth_code_parameter_name,
            trusted_parameter_name=self._trusted_parameter_name,
            csrf_parameter_name=self._csrf_parameter,
            csrf_token_id=self._csrf_token_id,
            check_path=self._check_path,
            logout_path=self._logout_path,
            display_trusted_option=await self._offers_trust(token, request),
        )

    async def _offers_trust(
        self,
        token: TwoFactorTokenInterface,
        request: ServerRequestInterface,
    ) -> bool:
        """Tell whether the form offers to trust the browser the pending sign-in is made in."""
        provider = self._trusted_device_manager_provider
        user = token.get_user()
        if provider is None or user is None:
            return False
        if self._multi_factor and len(token.get_two_factor_providers()) > 1:
            return False
        return (await provider()).can_set_trusted_device(user, request, self._firewall_name)

    async def _answer(self, request_event: RequestEvent, response: ResponseInterface) -> None:
        """Set ``response`` on ``request_event`` as what the lifecycle can send.

        The kernel's own response is set as it is; a pure message is converted
        through the bridge first.
        """
        if isinstance(response, FrameworkResponse):
            request_event.set_response(response)
            return
        request_event.set_response(await self._bridge.create_response(response))
