"""choose_port: the port the server will actually be told to listen on."""

from __future__ import annotations

import socket
from typing import Final

from .exception import PortUnavailableError

__all__ = ["choose_port"]

_MAX_PORT: Final = 65535
_DEFAULT_HOST: Final = "127.0.0.1"


def choose_port(
    host: str | None, port: int | None, preferred_port: int | None, *, attempts: int = 50
) -> int:
    """Return a free port: the forced one, or the first free from the preferred.

    A forced port is tried once — busy is an error, not a suggestion to move.
    A preferred port starts a scan of consecutive ports, so a second project
    serves beside the first instead of failing on it.

    Raises:
        PortUnavailableError: When the forced port is busy, or the scan ends
            without a free port.
        ValueError: When neither a forced nor a preferred port is given.
    """
    if port is not None:
        if _free(host, port):
            return port
        raise PortUnavailableError(port)
    if preferred_port is None:
        raise ValueError("choose_port needs a forced or a preferred port")
    candidate = preferred_port
    for _ in range(attempts):
        if candidate > _MAX_PORT:
            break
        if _free(host, candidate):
            return candidate
        candidate += 1
    raise PortUnavailableError(preferred_port, candidate - 1)


def _free(host: str | None, port: int) -> bool:
    """Report whether a bind on the host and port succeeds, then let it go."""
    address = host if host is not None else _DEFAULT_HOST
    try:
        infos = socket.getaddrinfo(address, port, type=socket.SOCK_STREAM)
    except socket.gaierror:
        return False
    family, _, _, _, sockaddr = infos[0]
    with socket.socket(family, socket.SOCK_STREAM) as probe:
        try:
            probe.bind(sockaddr)
        except OSError:
            return False
    return True
