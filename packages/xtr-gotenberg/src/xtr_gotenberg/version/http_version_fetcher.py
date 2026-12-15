"""The version the Gotenberg server reports at ``/version``."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, final, override

from xtr_gotenberg.value_object.version import Version

from .version_fetcher_interface import VersionFetcherInterface

if TYPE_CHECKING:
    from xtr_http_client_contracts import HttpClientInterface

__all__ = ["HttpVersionFetcher"]


@final
class HttpVersionFetcher(VersionFetcherInterface):
    """Asks the Gotenberg server for its version the first time it is needed, then keeps it.

    The request goes to ``version`` relative to the client's ``base_uri``, so a server
    published under a path prefix is reached under it too. Gotenberg answers with the release
    as plain text.

    Nothing is requested when the fetcher is made. Callers asking at once wait for the one
    request under way rather than each making their own; a request that fails keeps nothing,
    so the next caller asks again.
    """

    __slots__ = ("_http_client", "_lock", "_version")

    def __init__(self, http_client: HttpClientInterface) -> None:
        """Ask the server ``http_client`` reaches, once a version is needed.

        Args:
            http_client: The client whose ``base_uri`` is the Gotenberg server.
        """
        self._http_client = http_client
        self._lock = asyncio.Lock()
        self._version: Version | None = None

    @override
    async def get(self) -> Version:
        """Return the version the server reported, asking it the first time.

        Raises:
            xtr_http_client_contracts.exception.TransportError: When the server could not
                be reached.
            xtr_http_client_contracts.exception.HttpError: When the server answered
                ``version`` with an error status instead of a version.
            VersionCompatibilityError: When what the server answered is not a version.
        """
        async with self._lock:
            if self._version is None:
                async with await self._http_client.request("GET", "version") as response:
                    # A server that is not Gotenberg may answer with anything; what cannot
                    # be decoded is left for the version parser to refuse by name.
                    text = (await response.get_content()).decode("utf-8", "replace")
                self._version = Version.parse(text.strip())

            return self._version
