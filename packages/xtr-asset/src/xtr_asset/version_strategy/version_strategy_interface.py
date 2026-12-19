"""What turns an asset path into one that changes when the file does."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["VersionStrategyInterface"]


@runtime_checkable
class VersionStrategyInterface(Protocol):
    """Turns an asset path into one that changes when the file does.

    A browser may keep a file for as long as its URL stays the same, so a
    URL carrying the file's version lets it be cached for good and still
    fetched again the moment a new build replaces it. Both methods are
    awaited because a strategy may have to read a manifest first.
    """

    async def apply_version(self, path: str) -> str:
        """Return ``path`` with its version applied, ready to be prefixed into a URL.

        Raises:
            AssetError: When the strategy cannot version ``path``.
        """
        ...

    async def version(self, path: str) -> str:
        """Return the version of ``path`` alone.

        Raises:
            AssetError: When the strategy cannot version ``path``.
        """
        ...
