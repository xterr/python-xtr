"""What one entry point of a Vite build loads, in the order a page loads it."""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, final

from xtr_asset.exception import EntryNotFoundError

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_asset.manifest.manifest_entry import ManifestEntry

    from .tag import TagKind

__all__ = ["EntryGraph", "is_stylesheet"]

_STYLESHEET: Final = re.compile(
    r"\.(?:css|less|sass|scss|styl|stylus|pcss|postcss|sss)$", re.IGNORECASE
)
"""The extensions of a stylesheet, written plainly or in a language Vite compiles to CSS."""


def is_stylesheet(path: str) -> bool:
    """Return whether ``path`` names a stylesheet rather than a script."""
    return _STYLESHEET.search(path) is not None


@final
@dataclass(frozen=True, slots=True)
class EntryGraph:
    """One entry point, and the chunks it imports statically, the deepest first.

    A chunk it imports only lazily is fetched by the browser when the import
    runs, so it is not here: preloading it would load code the page may never
    run.

    Attributes:
        entry: The entry point.
        chunks: Every chunk it imports statically, directly or through
            another, each once, a chunk before the chunks importing it.
        integrities: The integrity hash the manifest writes for a built file,
            by file.
    """

    entry: ManifestEntry
    chunks: tuple[ManifestEntry, ...]
    integrities: Mapping[str, str]

    @classmethod
    def read(cls, name: str, entries: Mapping[str, ManifestEntry], source: str) -> EntryGraph:
        """Return the graph of the entry point ``name`` among ``entries``.

        Raises:
            EntryNotFoundError: When ``name`` is no entry point of ``entries``,
                read from ``source``.
        """
        entry = entries.get(name)
        if entry is None or not entry.is_entry:
            points = [key for key, known in entries.items() if known.is_entry]
            # Every entry point, closest first: a build has few of them.
            closest = difflib.get_close_matches(name, points, n=max(len(points), 1), cutoff=0)
            raise EntryNotFoundError(name, source, tuple(closest))
        return cls(
            entry,
            _imported_chunks(entry, entries),
            {known.file: known.integrity for known in entries.values() if known.integrity},
        )

    def scripts(self) -> tuple[tuple[TagKind, str], ...]:
        """Return the files a page runs, each with what its tag does with it.

        The entry runs as a module, and each chunk it imports is preloaded so
        the browser fetches them all at once, instead of one import after the
        other. An entry that is a stylesheet is linked instead.
        """
        if is_stylesheet(self.entry.file):
            return (("stylesheet", self.entry.file),)
        return (
            ("script", self.entry.file),
            *(("modulepreload", chunk.file) for chunk in self.chunks),
        )

    def stylesheets(self) -> tuple[tuple[TagKind, str], ...]:
        """Return the stylesheets a page links: the entry's, then its chunks', each once."""
        own = (self.entry.file,) if is_stylesheet(self.entry.file) else ()
        imported = (stylesheet for chunk in self.chunks for stylesheet in chunk.css)
        return tuple(
            ("stylesheet", stylesheet)
            for stylesheet in dict.fromkeys((*own, *self.entry.css, *imported))
        )


def _imported_chunks(
    entry: ManifestEntry, entries: Mapping[str, ManifestEntry]
) -> tuple[ManifestEntry, ...]:
    """Return the chunks ``entry`` imports statically, depth first, a chunk after its own."""
    seen: set[str] = set()

    def imported_by(chunk: ManifestEntry) -> list[ManifestEntry]:
        found: list[ManifestEntry] = []
        for key in chunk.imports:
            importee = entries.get(key)
            # An import the manifest has no entry for cannot be preloaded; the
            # browser still fetches it once the chunk importing it runs.
            if key in seen or importee is None:
                continue
            seen.add(key)
            found.extend(imported_by(importee))
            found.append(importee)
        return found

    return tuple(imported_by(entry))
