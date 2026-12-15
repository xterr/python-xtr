"""Where the loader reads templates from, as ``debug:jinja`` shows it: from the project."""

from __future__ import annotations

import os
from difflib import get_close_matches
from pathlib import Path
from typing import TYPE_CHECKING, Final, final

from xtr_jinja.loader import FilesystemLoader

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping, Sequence

__all__ = ["ProjectPaths", "close_matches", "table_rows"]

_GAP: Final = ("", "")
"""The row setting a namespace of several directories apart from the next."""

_CLOSE: Final = 2 / 3
"""How alike a suggestion is to the word it replaces: two thirds of it, at least.

Template names share their extensions, which alone make two of them more than half alike, so
a looser bar suggests names with nothing else in common.
"""


def close_matches(word: str, candidates: Collection[str]) -> list[str]:
    """Return the candidates close enough to ``word`` to be what was meant, closest first."""
    return get_close_matches(word, candidates, cutoff=_CLOSE)


@final
class ProjectPaths:
    """The directories of a loader, and the files it finds, relative to the project."""

    __slots__ = ("_loader", "_project_dir")

    def __init__(self, loader: FilesystemLoader, project_dir: str) -> None:
        """Show the directories of ``loader``, those under ``project_dir`` relative to it."""
        self._loader = loader
        self._project_dir = Path(project_dir)

    def relative(self, path: str | Path) -> str:
        """Return ``path`` relative to the project when it is under it, else as it is."""
        absolute = self._project_dir / path
        if absolute.is_relative_to(self._project_dir):
            return str(absolute.relative_to(self._project_dir))
        return str(path)

    def of(self, namespace: str | None = None) -> dict[str, list[str]]:
        """Return the directories of every namespace — or of ``namespace`` alone, if it has any.

        Each is keyed as a template names it — ``@<namespace>`` — and the main namespace,
        which a template does not name, as ``(None)``.
        """
        namespaces = self._loader.get_namespaces()
        if namespace is not None:
            namespaces = [namespace] if namespace in namespaces else []
        return {
            "(None)" if name == FilesystemLoader.MAIN_NAMESPACE else f"@{name}": [
                self.relative(path) for path in self._loader.get_paths(name)
            ]
            for name in namespaces
        }

    def stray_overrides(self, default_path: str, bundle_names: Collection[str]) -> list[str]:
        """Warn of every ``<default_path>/bundles/<name>`` directory no active bundle is named.

        Its templates override nothing: no namespace reads it.
        """
        overrides = self._project_dir / default_path / "bundles"
        if not overrides.is_dir():
            return []
        warnings: list[str] = []
        for directory in sorted(path for path in overrides.iterdir() if path.is_dir()):
            if directory.name in bundle_names:
                continue
            warning = f'Path "{self.relative(directory)}" not matching any bundle found'
            match close_matches(directory.name, bundle_names):
                case []:
                    warnings.append(warning)
                case [alternative]:
                    warnings.append(f'{warning}, did you mean "{alternative}"?')
                case alternatives:
                    listed = "".join(f"\n  - {alternative}" for alternative in alternatives)
                    warnings.append(f"{warning}, did you mean one of these:{listed}")
        return warnings


def table_rows(paths: Mapping[str, Sequence[str]]) -> list[tuple[str, str]]:
    """Return a row per directory, its namespace on the first; a gap around a group of several."""
    rows: list[tuple[str, str]] = []
    for label, directories in paths.items():
        grouped = len(directories) > 1
        if grouped and rows and rows[-1] != _GAP:
            rows.append(_GAP)
        rows.extend(
            ("" if index else label, f"{directory}{os.sep}")
            for index, directory in enumerate(directories)
        )
        if grouped:
            rows.append(_GAP)
    if rows and rows[-1] == _GAP:
        _ = rows.pop()
    return rows
