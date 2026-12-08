"""Skipping the second step for a browser the user trusted."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_http.authentication.authentication_utils import AuthenticationUtils

from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.trusted_device._manager_provider import manager_provider

from .two_factor_condition_interface import TwoFactorConditionInterface

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )
    from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
        TrustedDeviceManagerInterface,
    )

__all__ = ["TrustedDeviceCondition"]


@final
class TrustedDeviceCondition(TwoFactorConditionInterface):
    """Skips the second step when the sign-in comes from a browser the user trusted.

    The browser's cookie is weighed by the manager of the trusted browsers,
    for the user, the realm and the firewall of the sign-in; honouring it
    changes the cookie. A sign-in let through this way proved no second
    factor, so it records none: its token is marked
    :attr:`~xtr_security_two_factor.authentication.token.TwoFactorTokenAttributes.TRUSTED_DEVICE`
    instead, and a sensitive action demanding a recent second factor asks
    for one.

    A sign-in asked for afresh — a re-authentication, an authorization
    server's ``prompt=login`` or exceeded ``max_age`` — proves every factor
    again: while the request carries a re-authentication, the browser is not
    even weighed, unless the deployment honours trusted browsers then too.

    The manager may be handed in as an async function building it, called
    the first time a browser is weighed: a sign-in an earlier condition
    settled never builds it.
    """

    __slots__ = ("_honored_on_re_authentication", "_trusted_device_manager_provider")

    def __init__(
        self,
        trusted_device_manager: TrustedDeviceManagerInterface
        | Callable[[], Awaitable[TrustedDeviceManagerInterface]],
        *,
        honored_on_re_authentication: bool = False,
    ) -> None:
        """Weigh the browser through ``trusted_device_manager``.

        Args:
            trusted_device_manager: Tells a trusted browser, and changes its
                cookie — or an async function building it, called the first
                time a browser is weighed.
            honored_on_re_authentication: Whether a trusted browser skips the
                second step of a re-authentication too.
        """
        self._trusted_device_manager_provider = manager_provider(trusted_device_manager)
        self._honored_on_re_authentication = honored_on_re_authentication

    @override
    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        """Tell whether the sign-in comes from no trusted browser, or is a re-authentication."""
        request = context.get_request()
        if (
            not self._honored_on_re_authentication
            and await AuthenticationUtils(request).get_re_authentication_attribute() is not None
        ):
            return True
        manager = await self._trusted_device_manager_provider()
        trusted = await manager.is_trusted_device(
            context.get_user(),
            request,
            context.get_firewall_name(),
            realm=context.get_realm(),
        )
        if not trusted:
            return True
        context.get_token().set_attribute(TwoFactorTokenAttributes.TRUSTED_DEVICE, value=True)
        return False
