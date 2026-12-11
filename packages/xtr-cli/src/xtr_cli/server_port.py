"""choose_port: the port the server will actually be told to listen on."""

from __future__ import annotations

import socket
from typing import Final

from .exception import PortUnavailableError

__all__ = ["choose_port"]

_MAX_PORT: Final = 65535
_LOOPBACK: Final = "127.0.0.1"


def choose_port(port: int | None, preferred_port: int | None, *, attempts: int = 50) -> int:
    """Return a free port: the forced one, or the first free from the preferred.

    A forced port is tried once — busy is an error, not a suggestion to move.
    A preferred port starts a scan of consecutive ports, so a second project
    serves beside the first instead of failing on it. Availability is probed
    on loopback: the host asked for may not be an interface of this machine,
    and the server itself does the real bind.

    Raises:
        PortUnavailableError: When the forced port is busy, or the scan ends
            without a free port.
        ValueError: When neither a forced nor a preferred port is given.
    """
    if port is not None:
        if _free(port):
            return port
        raise PortUnavailableError(port)
    if preferred_port is None:
        raise ValueError("choose_port needs a forced or a preferred port")
    candidate = preferred_port
    for _ in range(attempts):
        if candidate > _MAX_PORT:
            break
        if _free(candidate):
            return candidate
        candidate += 1
    raise PortUnavailableError(preferred_port, candidate - 1)


def _free(port: int) -> bool:
    """Report whether a bind on loopback and the port succeeds, then let it go."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.bind((_LOOPBACK, port))
        except OSError:
            return False
    return True
