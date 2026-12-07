"""What supplies the addresses a sign-in may skip its second step from."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

__all__ = ["IpWhitelistProviderInterface"]


@runtime_checkable
class IpWhitelistProviderInterface(Protocol):
    """Supplies the allow list a sign-in is weighed against.

    Asked once per first factor, with its context, so the list may depend on
    the sign-in — a tenant's own office network — or live in a store an
    administrator edits: asynchronous for that reason.
    """

    async def get_whitelisted_ips(self, context: AuthenticationContextInterface) -> Sequence[str]:
        """Return the addresses and networks the sign-in ``context`` describes may come from.

        Each a single address, or a network in CIDR notation such as
        ``10.0.0.0/8``; IPv4 and IPv6 alike.
        """
        ...
