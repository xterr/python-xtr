"""No port the server could listen on."""

from __future__ import annotations

from typing import final

from .cli_error import CliError

__all__ = ["PortUnavailableError"]


@final
class PortUnavailableError(CliError):
    """A forced port is busy, or a whole scan found nothing free.

    Attributes:
        port: The forced port, or the first port of the scan.
        last: The last port of the scan, or ``None`` for a forced port.
    """

    port: int
    last: int | None

    def __init__(self, port: int, last: int | None = None) -> None:
        """Record the port, and the end of the range when one was scanned."""
        self.port = port
        self.last = last
        message = (
            f"port {port} is already in use"
            if last is None
            else f"no available port from {port} to {last}"
        )
        super().__init__(message)
