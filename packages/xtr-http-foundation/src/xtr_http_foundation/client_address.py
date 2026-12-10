"""The address a request came from, as the server that accepted it reported it."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["client_address"]

_CLIENT: Final = "client"
"""Where the server reports who it is talking to: the address first, then the port."""


def client_address(request: ServerRequestInterface) -> str:
    """Return the address the server accepted ``request`` from, or no address at all.

    Nothing about a request itself says where it came from — only the server
    that accepted it knows, and it says so among the environment parameters. A
    server that said nothing, or said something that is not an address, leaves
    the question unanswerable, which the checks below read as an address no
    network holds.

    The address is the one the server accepted the connection from, so a
    request that travelled through a proxy comes from the proxy: a rule about
    the original caller belongs where the forwarded headers are trusted and
    resolved.
    """
    client = request.get_server_params().get(_CLIENT)
    if isinstance(client, str) or not isinstance(client, Sequence):
        return ""

    first = client[0] if client else None

    return first if isinstance(first, str) else ""
