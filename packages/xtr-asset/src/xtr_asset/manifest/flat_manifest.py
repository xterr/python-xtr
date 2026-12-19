"""A manifest mapping each logical path straight to its built file."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

from xtr_asset.exception import ManifestError

from ._manifest_file import ManifestFile
from .manifest_entry import ManifestEntry
from .manifest_interface import ManifestInterface

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

__all__ = ["FlatManifest"]


@final
class FlatManifest(ManifestInterface):
    """A manifest mapping each logical path straight to its built file.

    ``{"images/logo.png": "images/logo.9f2c.png"}``: the shape most build
    tools other than Vite write, and the simplest one to write by hand. Its
    entries carry only their file — there is no graph of imports to follow.
    """

    __slots__ = ("_file",)

    def __init__(self, path: Path, reload: bool) -> None:
        """Read the manifest at ``path`` at the first lookup.

        Args:
            path: The manifest file.
            reload: Whether a rebuild is picked up — the file is stat'ed at
                every lookup and read again once it changed — rather than the
                first read being kept for the life of the process. For
                development, with the build watching the sources.
        """
        self._file = ManifestFile(path, reload, _parse)

    @override
    async def entry(self, name: str) -> ManifestEntry:
        """Return the built file of the logical path ``name``."""
        return await self._file.entry(name)

    @override
    async def entries(self) -> Mapping[str, ManifestEntry]:
        """Return every entry, keyed by logical path."""
        return await self._file.entries()

    @override
    async def files(self) -> frozenset[str]:
        """Return every built file."""
        return await self._file.files()


def _parse(path: Path, document: object) -> dict[str, ManifestEntry]:
    if not isinstance(document, dict):
        raise ManifestError(
            path, "it is not a JSON object mapping each logical path to its built file"
        )
    entries: dict[str, ManifestEntry] = {}
    for key, file in cast("dict[str, object]", document).items():
        if not isinstance(file, str):
            raise ManifestError(path, f'the value of "{key}" is not a string')
        entries[key] = ManifestEntry(file=file)
    return entries
