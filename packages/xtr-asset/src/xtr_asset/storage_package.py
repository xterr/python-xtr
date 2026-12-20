"""Assets kept in a storage, at the addresses the storage hands out."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from ._absolute_url import is_absolute_url
from .package_interface import PackageInterface

if TYPE_CHECKING:
    # Only named in annotations, so this package imports without the storage extra.
    from xtr_storage import StorageOperatorInterface

    from .version_strategy.version_strategy_interface import VersionStrategyInterface

__all__ = ["StoragePackage"]


@final
class StoragePackage(PackageInterface):
    """Addresses versioned asset paths through a storage's public URLs.

    For files kept in a storage — a bucket a content delivery host publishes —
    rather than in the build's output: the storage knows where it is
    published, so the URL is the one it hands out for the versioned path.
    Needs the ``storage`` extra.

    A version strategy that returns a URL of its own is not overruled, and a
    URL of its own passes through untouched, so a path must never come from
    a request or a user.
    """

    __slots__ = ("_storage", "_version_strategy")

    def __init__(
        self,
        storage: StorageOperatorInterface,
        version_strategy: VersionStrategyInterface,
    ) -> None:
        """Address paths through ``storage``, versioned by ``version_strategy``.

        Args:
            storage: The storage the files are kept in, configured to hand
                out public URLs.
            version_strategy: How each path is versioned.
        """
        self._storage = storage
        self._version_strategy = version_strategy

    @override
    async def url(self, path: str) -> str:
        """Return the public URL of ``path`` versioned.

        Raises:
            UnableToGeneratePublicUrlError: When the storage has no public URL
                configured.
        """
        if is_absolute_url(path):
            return path
        versioned = await self._version_strategy.apply_version(path)
        if is_absolute_url(versioned):
            return versioned
        return await self._storage.public_url(versioned)

    @override
    async def version(self, path: str) -> str:
        """Return the version the strategy gives ``path``."""
        return await self._version_strategy.version(path)

    @override
    async def base_url(self, path: str) -> str:
        """Return the public URL of ``path``, never versioned.

        Raises:
            UnableToGeneratePublicUrlError: When the storage has no public URL
                configured.
        """
        if is_absolute_url(path):
            return path
        return await self._storage.public_url(path)
