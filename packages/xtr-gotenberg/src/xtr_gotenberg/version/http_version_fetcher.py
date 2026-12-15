"""The version the Gotenberg server reports at ``/version``."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, final, override

from .version_fetcher_interface import VersionFetcherInterface

if TYPE_CHECKING:
    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.value_object.version import Version

__all__ = ["HttpVersionFetcher"]


@final
class HttpVersionFetcher(VersionFetcherInterface):
    """Asks the Gotenberg server for its version the first time it is needed, then keeps it.

    The question goes through the Gotenberg client, the one place that knows how the server
    is reached and how its answers are read.

    Nothing is requested when the fetcher is made. Callers asking at once wait for the one
    request under way rather than each making their own; a request that fails keeps nothing,
    so the next caller asks again.
    """

    __slots__ = ("_gotenberg_client", "_lock", "_version")

    def __init__(self, gotenberg_client: GotenbergClientInterface) -> None:
        """Ask the server ``gotenberg_client`` reaches, once a version is needed.

        Args:
            gotenberg_client: The client that reaches the Gotenberg server.
        """
        self._gotenberg_client = gotenberg_client
        self._lock = asyncio.Lock()
        self._version: Version | None = None

    @override
    async def get(self) -> Version:
        """Return the version the server reported, asking it the first time.

        Raises:
            ClientError: When the server answered ``version`` with an error status.
            GotenbergRuntimeError: When the client has no server to send to.
            VersionCompatibilityError: When what the server answered is not a version.
        """
        async with self._lock:
            if self._version is None:
                self._version = await self._gotenberg_client.version()

            return self._version
