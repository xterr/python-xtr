"""Trusting the browser a second step was finished on, when the user asked."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_security_http.event.login_success_event import LoginSuccessEvent

from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)
from xtr_security_two_factor.authenticator.passport.badge.trusted_device_badge import (
    TrustedDeviceBadge,
)
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.trusted_device._manager_provider import manager_provider

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Mapping

    from xtr_event_dispatcher import SubscribedEvents

    from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
        TrustedDeviceManagerInterface,
    )

__all__ = ["PRIORITY", "TrustedDeviceListener"]

#: The priority the browser is trusted at on the login-success event: the
#: default, once the login stored its token and moved its session.
PRIORITY: Final = 0


@final
class TrustedDeviceListener(EventSubscriberInterface):
    """Trusts the browser of a login that finished its second step, when the user asked.

    Only a login of the second step's own counts — its passport carries the
    code and the badge asking to trust the browser — and only once it
    finished: a login still owing another provider, whose token is still
    pending, trusts nothing yet. A login that skipped the second step —
    through a trusted browser, among others — carries neither, so a browser
    is never trusted, nor its trust prolonged, without a second factor proven.

    The manager stages the cookie on the request; the response pass writes it
    onto whatever response is finally sent — the success handler's redirect.
    It may be handed in as an async function building it, called only for a
    login that asked to trust its browser: every other login of the firewall
    goes through without it.

    A plain class: the wiring registers one per firewall, on that firewall's
    own dispatcher, when the deployment lets users trust a browser.
    """

    __slots__ = ("_realm", "_trusted_device_manager_provider")

    def __init__(
        self,
        trusted_device_manager: TrustedDeviceManagerInterface
        | Callable[[], Awaitable[TrustedDeviceManagerInterface]],
        *,
        realm: str = "default",
    ) -> None:
        """Trust browsers through ``trusted_device_manager``, in the firewall's realm.

        Args:
            trusted_device_manager: Trusts the browser and stages its cookie —
                or an async function building it, called for a login asking
                to trust its browser.
            realm: The realm the firewall keeps its users' second factors
                under.
        """
        self._trusted_device_manager_provider = manager_provider(trusted_device_manager)
        self._realm = realm

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Listen to a successful login, at :data:`PRIORITY`."""
        return {LoginSuccessEvent: ("on_successful_login", PRIORITY)}

    async def on_successful_login(self, event: LoginSuccessEvent) -> None:
        """Trust the browser of a login that finished its second step and asked for it."""
        token = event.get_authenticated_token()
        if isinstance(token, TwoFactorTokenInterface):
            return
        passport = event.get_passport()
        if (
            passport.get_badge(TrustedDeviceBadge) is None
            or passport.get_badge(TwoFactorCodeCredentials) is None
        ):
            return
        user = token.get_user()
        request = event.get_request()
        firewall_name = event.get_firewall_name()
        if user is None:
            return
        manager = await self._trusted_device_manager_provider()
        if not manager.can_set_trusted_device(user, request, firewall_name):
            return
        await manager.add_trusted_device(user, request, firewall_name, realm=self._realm)
