"""What a build manifest answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .manifest_entry import ManifestEntry

__all__ = ["ManifestInterface"]


@runtime_checkable
class ManifestInterface(Protocol):
    """A map from the names a template knows to the files a build wrote.

    Every lookup is awaited, because the first one reads the manifest from
    disk and, while developing, a later one reads it again after a rebuild.
    """

    async def entry(self, name: str) -> ManifestEntry:
        """Return what the build wrote for ``name``.

        Raises:
            AssetNotFoundError: When the manifest has no such name; the
                closest names it has are suggested.
            ManifestError: When the manifest cannot be read.
        """
        ...

    async def entries(self) -> Mapping[str, ManifestEntry]:
        """Return every entry, keyed by name.

        Raises:
            ManifestError: When the manifest cannot be read.
        """
        ...

    async def files(self) -> frozenset[str]:
        """Return every file the build wrote: built files, stylesheets and assets.

        This is what may be handed to a browser, so delivery checks a request
        against it before touching the filesystem.

        Raises:
            ManifestError: When the manifest cannot be read.
        """
        ...
