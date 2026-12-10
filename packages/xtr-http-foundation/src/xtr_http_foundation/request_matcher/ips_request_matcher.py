"""A matcher over the address a request came from."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_http_foundation.client_address import client_address
from xtr_http_foundation.ip_utils import IpUtils
from xtr_http_foundation.request_matcher_interface import RequestMatcherInterface

from ._comma_separated import comma_separated

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["IpsRequestMatcher"]


@final
class IpsRequestMatcher(RequestMatcherInterface):
    """Claims a request that came from one of the addresses or networks named.

    The address is the one the server accepted the connection from, so a request
    that travelled through a proxy comes from the proxy: a rule about the
    original caller belongs where the forwarded headers are trusted and resolved.

    A matcher naming no address at all claims every request: it constrains
    nothing.
    """

    __slots__ = ("_ips",)

    def __init__(self, ips: Sequence[str] | str) -> None:
        """Record the addresses and networks a request may come from.

        Args:
            ips: A single address, a network in CIDR notation such as
                ``192.168.1.0/24``, or several of either; any of them may hold
                a comma-separated list.
        """
        self._ips = comma_separated(ips)

    @override
    async def matches(self, request: ServerRequestInterface) -> bool:
        """Tell whether ``request`` came from any of the addresses this matcher names."""
        if not self._ips:
            return True

        return IpUtils.check_ip(client_address(request), self._ips)
