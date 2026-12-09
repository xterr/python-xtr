"""The client a request is counted as: an IPv4 address, or an IPv6 /64.

Nothing about a request itself says where it came from — only the server
that accepted it knows, and it says so among the environment parameters.
One subscriber is handed a whole /64 and picks any address in it at will,
so counting each address would let one client count as many: an IPv6
address counts as the /64 it belongs to, and every request whose address
the server did not report readable counts under one shared key rather
than under none.
"""

from __future__ import annotations

import ipaddress
from collections.abc import Sequence
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["client_key"]

_CLIENT: Final = "client"
"""Where the server reports who it is talking to: the address first, then the port."""

_SUBSCRIBER_PREFIX: Final = 64
"""The IPv6 prefix one subscriber is handed, and so the span counted as one client."""


def client_key(request: ServerRequestInterface) -> str:
    """Return the client ``request`` is counted as.

    An IPv4 address is the client; an IPv6 one is its /64 — an IPv4-mapped
    one reads as the IPv4 address it carries. A server that reported nothing
    readable leaves every such request one client, counted under one key
    rather than under none; a name that is no address is kept as reported.
    """
    reported = _reported_address(request)
    try:
        address = ipaddress.ip_address(reported)
    except ValueError:
        return reported
    if isinstance(address, ipaddress.IPv6Address):
        if address.ipv4_mapped is not None:
            return str(address.ipv4_mapped)
        return str(ipaddress.IPv6Network((address, _SUBSCRIBER_PREFIX), strict=False))
    return str(address)


def _reported_address(request: ServerRequestInterface) -> str:
    """Return the address the server reported, or the empty one when it reported none."""
    client = request.get_server_params().get(_CLIENT)
    if isinstance(client, str) or not isinstance(client, Sequence):
        return ""
    first = client[0] if client else None
    return first if isinstance(first, str) else ""
