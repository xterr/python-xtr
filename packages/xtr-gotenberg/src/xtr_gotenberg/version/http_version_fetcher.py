"""The version the Gotenberg server reports at ``/version``."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, final, override
from weakref import WeakKeyDictionary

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

    A lock can be waited on from the event loop it was first waited on from only, and one
    fetcher may serve several — two ``asyncio.run`` calls, threads each running a loop — so
    each loop's callers wait on a lock of their own, forgotten with the loop. The version, once
    known, is every loop's.
    """

    __slots__ = ("_gotenberg_client", "_locks", "_version")

    def __init__(self, gotenberg_client: GotenbergClientInterface) -> None:
        """Ask the server ``gotenberg_client`` reaches, once a version is needed.

        Args:
            gotenberg_client: The client that reaches the Gotenberg server.
        """
        self._gotenberg_client = gotenberg_client
        self._locks: WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = (
            WeakKeyDictionary()
        )
        self._version: Version | None = None

    @override
    async def get(self) -> Version:
        """Return the version the server reported, asking it the first time.

        Raises:
            ClientError: When the server answered ``version`` with an error status.
            GotenbergRuntimeError: When the client has no server to send to.
            VersionCompatibilityError: When what the server answered is not a version.
        """
        loop = asyncio.get_running_loop()
        lock = self._locks.get(loop)
        if lock is None:
            lock = self._locks[loop] = asyncio.Lock()
        async with lock:
            if self._version is None:
                self._version = await self._gotenberg_client.version()

            return self._version
