"""The allow list of addresses a sign-in may skip its second step from.

- :class:`IpWhitelistProviderInterface` — supplies the list, for one sign-in.
- :class:`DefaultIpWhitelistProvider` — one list, the same for every sign-in.
"""

from __future__ import annotations

from .default_ip_whitelist_provider import DefaultIpWhitelistProvider
from .ip_whitelist_provider_interface import IpWhitelistProviderInterface

__all__ = ["DefaultIpWhitelistProvider", "IpWhitelistProviderInterface"]
