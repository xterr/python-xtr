"""The version the application says its Gotenberg server runs."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .version_fetcher_interface import VersionFetcherInterface

if TYPE_CHECKING:
    from xtr_gotenberg.value_object.version import Version

__all__ = ["StaticVersionFetcher"]


@final
class StaticVersionFetcher(VersionFetcherInterface):
    """Hands back the version it was given, and never asks the server.

    For an application that knows which release it deploys: the version is checked without
    a request to ``/version`` first.
    """

    __slots__ = ("_version",)

    def __init__(self, version: Version) -> None:
        """Answer with ``version`` from now on.

        Args:
            version: The release the Gotenberg server runs.
        """
        self._version = version

    @override
    async def get(self) -> Version:
        """Return the version this fetcher was given."""
        return self._version
