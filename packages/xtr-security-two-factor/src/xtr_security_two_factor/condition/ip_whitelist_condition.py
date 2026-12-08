"""Skipping the second step for a sign-in from an address the application trusts."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Final, final, override

from xtr_http_foundation import IpUtils

from .two_factor_condition_interface import TwoFactorConditionInterface

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )
    from xtr_security_two_factor.ip_whitelist.ip_whitelist_provider_interface import (
        IpWhitelistProviderInterface,
    )

__all__ = ["IpWhitelistCondition"]

_CLIENT: Final = "client"
"""Where the server reports who it is talking to: the address first, then the port."""


@final
class IpWhitelistCondition(TwoFactorConditionInterface):
    """Skips the second step for a first factor from an address on the allow list.

    An office network, a VPN: an application may decide that the network a
    sign-in comes from stands in for the second factor. The address is the one
    the server accepted the connection from — the one the family's login
    throttling counts attempts under — so a sign-in that came through a proxy
    comes from the proxy: resolving forwarded headers is the server's job, and
    a condition trusting them would let any client name its own address. A
    sign-in from no address the server named is on no list, and goes through
    its second step.

    The list is weighed with :meth:`~xtr_http_foundation.IpUtils.check_ip`,
    for which a list naming no address holds none, never through an
    :class:`~xtr_http_foundation.IpsRequestMatcher`, which claims every
    request when it names no address: an allow list left empty must skip
    nobody. An entry of an application's own list that names no address or
    network — a blank one read from an unset variable, a typing mistake —
    holds none either, and skips nobody; the configured list refuses such an
    entry outright.
    """

    __slots__ = ("_ip_whitelist_provider",)

    def __init__(self, ip_whitelist_provider: IpWhitelistProviderInterface) -> None:
        """Record what supplies the allow list.

        Args:
            ip_whitelist_provider: Supplies the addresses and networks a sign-in
                may skip its second step from.
        """
        self._ip_whitelist_provider = ip_whitelist_provider

    @override
    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        """Tell whether the first factor came from an address off the allow list."""
        allowed = await self._ip_whitelist_provider.get_whitelisted_ips(context)
        return not IpUtils.check_ip(_client_address(context.get_request()), allowed)


def _client_address(request: ServerRequestInterface) -> str:
    """Return the address the server accepted ``request`` from, or no address at all.

    Nothing about a request itself says where it came from — only the server
    that accepted it knows, and it says so among the server parameters. A
    server that said nothing, or said something that is not an address, leaves
    an address no network holds.
    """
    client = request.get_server_params().get(_CLIENT)
    if isinstance(client, str) or not isinstance(client, Sequence):
        return ""
    first = client[0] if client else None
    return first if isinstance(first, str) else ""
