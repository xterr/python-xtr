"""A manifest file, read at the first lookup and, while developing, again after each rebuild.

Every manifest format is read, cached and reloaded the same way, and differs
only in how its decoded document becomes entries. That part is all a reader
brings; this module does the rest.
"""

from __future__ import annotations

import asyncio
import difflib
import json
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, cast, final

from xtr_asset.exception import AssetNotFoundError, ManifestError

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping
    from pathlib import Path

    from .manifest_entry import ManifestEntry

__all__ = ["ManifestFile"]

type _Parse = Callable[[Path, object], dict[str, ManifestEntry]]
"""Turns a decoded document into entries, raising :class:`ManifestError` for a wrong shape."""

_MOST_ALTERNATIVES: Final = 5
"""How many close names an unknown one is offered, at most."""

_CLOSE_ENOUGH: Final = 0.6
"""How similar a name must be to the unknown one to be offered, from 0 to 1."""


@final
@dataclass(frozen=True, slots=True)
class _Snapshot:
    """The entries one read produced, and the file's signature taken just before it."""

    mtime_ns: int
    size: int
    entries: Mapping[str, ManifestEntry]
    files: frozenset[str]


@final
class ManifestFile:
    """One manifest file, read at the first lookup and kept.

    Nothing is read before a lookup, so building the service touches no disk
    and a manifest the build has not written yet fails only where it is
    needed. A failed read is not kept: the next lookup tries again.

    With ``reload``, the file is stat'ed before every lookup and read again
    once its modification time or size moved, for a build that rewrites it
    while the application runs.
    """

    __slots__ = ("_parse", "_path", "_reload", "_snapshot")

    def __init__(self, path: Path, reload: bool, parse: _Parse) -> None:
        """Read ``path`` with ``parse`` at the first lookup; with ``reload``, after rebuilds too."""
        self._path = path
        self._reload = reload
        self._parse = parse
        self._snapshot: _Snapshot | None = None

    async def entry(self, name: str) -> ManifestEntry:
        """Return the entry under ``name``.

        Raises:
            AssetNotFoundError: When there is none, naming the closest names.
            ManifestError: When the file cannot be read.
        """
        entries = (await self._read()).entries
        found = entries.get(name)
        if found is None:
            raise AssetNotFoundError(
                name, f'the manifest "{self._path}"', _alternatives(name, entries)
            )
        return found

    async def entries(self) -> Mapping[str, ManifestEntry]:
        """Return every entry, keyed by name, in a mapping no caller can change.

        Raises:
            ManifestError: When the file cannot be read.
        """
        return (await self._read()).entries

    async def files(self) -> frozenset[str]:
        """Return the built file, stylesheets and assets of every entry.

        Raises:
            ManifestError: When the file cannot be read.
        """
        return (await self._read()).files

    async def _read(self) -> _Snapshot:
        kept = self._snapshot
        if kept is not None and not self._reload:
            return kept
        try:
            # Stat before reading: a rebuild landing between the two leaves a
            # signature older than the file, so the next lookup reads it again.
            # The other way round, the new signature would vouch for the old
            # content, and the rebuild would be missed for good.
            status = await asyncio.to_thread(self._path.stat)
            if kept is not None and (kept.mtime_ns, kept.size) == (
                status.st_mtime_ns,
                status.st_size,
            ):
                return kept
            content = await asyncio.to_thread(self._path.read_bytes)
        except FileNotFoundError as error:
            raise ManifestError(self._path, "it does not exist; build the assets first") from error
        entries = self._parse(self._path, self._decode(content))
        snapshot = _Snapshot(
            status.st_mtime_ns,
            status.st_size,
            MappingProxyType(entries),
            frozenset(
                path
                for entry in entries.values()
                for path in (entry.file, *entry.css, *entry.assets)
            ),
        )
        # Signature and entries are swapped in one assignment, so a lookup
        # running alongside never pairs the new signature with the old entries.
        self._snapshot = snapshot
        return snapshot

    def _decode(self, content: bytes) -> object:
        try:
            return cast("object", json.loads(content))
        except ValueError as error:
            raise ManifestError(self._path, f"it is not valid JSON ({error})") from error


def _alternatives(name: str, entries: Iterable[str]) -> tuple[str, ...]:
    """Return the names closest to ``name``, best first, then those containing it."""
    known = list(entries)
    close = difflib.get_close_matches(name, known, n=_MOST_ALTERNATIVES, cutoff=_CLOSE_ENOUGH)
    containing = [key for key in known if name in key]
    return tuple(dict.fromkeys([*close, *containing]))
