"""The manifest a Vite build writes."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

from xtr_asset.exception import ManifestError

from ._manifest_file import ManifestFile
from .manifest_entry import ManifestEntry
from .manifest_interface import ManifestInterface

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

__all__ = ["ViteManifest"]


@final
class ViteManifest(ManifestInterface):
    """The manifest a Vite build writes, ``.vite/manifest.json`` in its output directory.

    A key is a source path relative to the project root — ``src/main.ts`` —
    or, for a chunk several entries share, its file name behind an
    underscore. Its value says what the build wrote for it: the file, the
    stylesheets and assets it imports, and the keys of the chunks it imports,
    which a caller follows through the manifest to preload them.

    Fields this reader has no use for are skipped, so a manifest from a newer
    build carrying more of them still reads.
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
        """Return what the build wrote for the source path or chunk ``name``."""
        return await self._file.entry(name)

    @override
    async def entries(self) -> Mapping[str, ManifestEntry]:
        """Return every chunk and asset, keyed by source path or chunk name."""
        return await self._file.entries()

    @override
    async def files(self) -> frozenset[str]:
        """Return every file the build wrote, stylesheets and assets included."""
        return await self._file.files()


def _parse(path: Path, document: object) -> dict[str, ManifestEntry]:
    if not isinstance(document, dict):
        raise ManifestError(
            path, "it is not a JSON object mapping each name to what the build wrote for it"
        )
    chunks = cast("dict[str, object]", document)
    return {key: _Chunk(path, key, chunk).entry() for key, chunk in chunks.items()}


@final
class _Chunk:
    """One value of the manifest, read field by field into an entry."""

    __slots__ = ("_fields", "_key", "_path")

    def __init__(self, path: Path, key: str, chunk: object) -> None:
        if not isinstance(chunk, dict):
            raise ManifestError(path, f'"{key}" is not a JSON object')
        self._path = path
        self._key = key
        self._fields = cast("dict[str, object]", chunk)

    def entry(self) -> ManifestEntry:
        file = self._fields.get("file")
        if not isinstance(file, str):
            raise self._invalid("file", "a string")
        return ManifestEntry(
            file=file,
            css=self._texts("css"),
            imports=self._texts("imports"),
            dynamic_imports=self._texts("dynamicImports"),
            assets=self._texts("assets"),
            is_entry=self._flag("isEntry"),
            integrity=self._text("integrity"),
            src=self._text("src"),
        )

    def _texts(self, field: str) -> tuple[str, ...]:
        value = self._fields.get(field)
        if value is None:
            return ()
        if isinstance(value, list):
            items = cast("list[object]", value)
            texts = tuple(item for item in items if isinstance(item, str))
            if len(texts) == len(items):
                return texts
        raise self._invalid(field, "a list of strings")

    def _flag(self, field: str) -> bool:
        value = self._fields.get(field)
        if value is None:
            return False
        if isinstance(value, bool):
            return value
        raise self._invalid(field, "true or false")

    def _text(self, field: str) -> str | None:
        value = self._fields.get(field)
        if value is None or isinstance(value, str):
            return value
        raise self._invalid(field, "a string")

    def _invalid(self, field: str, expected: str) -> ManifestError:
        return ManifestError(self._path, f'the "{field}" of "{self._key}" is not {expected}')
