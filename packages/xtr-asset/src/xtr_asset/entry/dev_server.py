"""The Vite dev server serving a package's entries while developing."""

from __future__ import annotations

import asyncio
import contextlib
from typing import TYPE_CHECKING, Final, final
from urllib.parse import urlsplit

from xtr_asset.exception import InvalidArgumentError

if TYPE_CHECKING:
    from xtr_clock import ClockInterface

__all__ = ["DevServer"]

_PROBE_TIMEOUT: Final = 0.2
"""How many seconds a dev server has to accept a connection before it is taken as stopped."""

_KEPT_FOR: Final = 2.0
"""How many seconds an answer is kept before the dev server is asked again."""

_DEFAULT_PORTS: Final = {"http": 80, "https": 443}


@final
class DevServer:
    """The Vite dev server serving a package's entries, and whether it runs right now.

    While it runs, a page loads each entry from it — its sources, compiled on
    request and replaced in the browser when they change — instead of the
    files the last build wrote. Whether it runs is asked by opening a
    connection to it, which it has a fifth of a second to accept; the answer
    is kept for two seconds, so a page rendering several entries asks once,
    and a server started or stopped is noticed on the next page.
    """

    __slots__ = ("_answer", "_clock", "_host", "_origin", "_port", "_probe_enabled", "_url_prefix")

    def __init__(
        self, origin: str, url_prefix: str, probe_enabled: bool, clock: ClockInterface
    ) -> None:
        """Load entries from ``origin``, under ``url_prefix``.

        Args:
            origin: The scheme, host and port the dev server answers on, as
                in ``http://localhost:5173``.
            url_prefix: The path the dev server serves the package under —
                the same one the application serves the build under, as the
                build's own base path says; ``""`` for the root.
            probe_enabled: Whether to ask the dev server if it runs; without,
                it is taken to run, and a page loads its entries from it even
                while it is stopped.
            clock: What the two seconds an answer is kept for are read from.

        Raises:
            InvalidArgumentError: When ``origin`` is not the origin of an
                HTTP server.
        """
        parts = urlsplit(origin)
        default_port = _DEFAULT_PORTS.get(parts.scheme.lower())
        try:
            port = parts.port or default_port
        except ValueError:  # a port out of range
            port = None
        if (
            default_port is None
            or port is None
            or not parts.hostname
            or parts.path
            or parts.query
            or parts.fragment
        ):
            raise InvalidArgumentError(
                f'"{origin}" is not an origin: write its scheme, host and port alone, as in '
                '"http://localhost:5173"'
            )
        self._origin = origin
        self._host = parts.hostname
        self._port = port
        trimmed = url_prefix.strip("/")
        self._url_prefix = f"/{trimmed}" if trimmed else ""
        self._probe_enabled = probe_enabled
        self._clock = clock
        self._answer: tuple[float, bool] | None = None

    @property
    def origin(self) -> str:
        """The scheme, host and port the dev server answers on.

        A content security policy lets a page load scripts from it, and
        connect to it for the updates it pushes over a websocket.
        """
        return self._origin

    def url(self, path: str) -> str:
        """Return the URL the dev server serves ``path`` at, under the package's prefix."""
        return f"{self._origin}{self._url_prefix}/{path}"

    async def running(self) -> bool:
        """Return whether the dev server accepts connections, as it did up to two seconds ago."""
        if not self._probe_enabled:
            return True
        now = self._clock.now().timestamp()
        answer = self._answer
        if answer is not None and now < answer[0]:
            return answer[1]
        running = await self._probe()
        # One assignment, so a probe running alongside never reads half of an answer.
        self._answer = (now + _KEPT_FOR, running)
        return running

    async def _probe(self) -> bool:
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(self._host, self._port), _PROBE_TIMEOUT
            )
        except OSError, TimeoutError:
            return False
        writer.close()
        # It accepted the connection, which is the answer; how it hangs up changes nothing.
        with contextlib.suppress(OSError):
            await writer.wait_closed()
        return True
