"""One allow list, the same for every sign-in: the one the configuration names."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from ._entries import refuse_unreadable_entries
from .ip_whitelist_provider_interface import IpWhitelistProviderInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

__all__ = ["DefaultIpWhitelistProvider"]


@final
class DefaultIpWhitelistProvider(IpWhitelistProviderInterface):
    """Supplies the list it was configured with, whoever signs in.

    Each entry is an address or a network in CIDR notation: one naming
    neither, or several entries written as one with commas, is refused as
    the provider is built — an entry read from the environment included —
    rather than allowing nobody without a word.
    """

    __slots__ = ("_ip_whitelist",)

    def __init__(self, ip_whitelist: Sequence[str]) -> None:
        """Record the allow list.

        Args:
            ip_whitelist: The addresses and networks a sign-in may skip its
                second step from. Copied, so a list changed afterwards changes
                nothing here.

        Raises:
            InvalidConfigurationError: When an entry names no address and no
                network, or several of them.
        """
        entries = tuple(ip_whitelist)
        refuse_unreadable_entries(entries)
        self._ip_whitelist = entries

    @override
    async def get_whitelisted_ips(self, context: AuthenticationContextInterface) -> Sequence[str]:
        """Return the configured list, whichever sign-in asks."""
        del context
        return self._ip_whitelist
