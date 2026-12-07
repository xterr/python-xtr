"""One allow list, the same for every sign-in: the one the configuration names."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .ip_whitelist_provider_interface import IpWhitelistProviderInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

__all__ = ["DefaultIpWhitelistProvider"]


@final
class DefaultIpWhitelistProvider(IpWhitelistProviderInterface):
    """Supplies the list it was configured with, whoever signs in."""

    __slots__ = ("_ip_whitelist",)

    def __init__(self, ip_whitelist: Sequence[str]) -> None:
        """Record the allow list.

        Args:
            ip_whitelist: The addresses and networks a sign-in may skip its
                second step from. Copied, so a list changed afterwards changes
                nothing here.
        """
        self._ip_whitelist = tuple(ip_whitelist)

    @override
    async def get_whitelisted_ips(self, context: AuthenticationContextInterface) -> Sequence[str]:
        """Return the configured list, whichever sign-in asks."""
        del context
        return self._ip_whitelist
