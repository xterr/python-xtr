"""The template files ``lint:jinja`` reads: named on its command line, or every one."""

from __future__ import annotations

import os
from fnmatch import fnmatchcase
from pathlib import Path
from typing import TYPE_CHECKING, final

from jinja2 import TemplateNotFound
from jinja2.loaders import split_template_path

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

    from xtr_jinja.loader import FilesystemLoader

__all__ = ["TemplateFiles"]


@final
class TemplateFiles:
    """Finds the template files under a file, a directory, or the directories of a namespace.

    Under a directory, a template is a file whose name matches one of the patterns, outside
    the excluded directories; a file named on its own is a template whatever its name. A file
    reached twice — through a namespace and through the default directory holding it — is
    found once.
    """

    __slots__ = ("_excludes", "_loader", "_name_patterns", "_project_dir")

    def __init__(
        self,
        loader: FilesystemLoader,
        project_dir: str,
        name_patterns: Sequence[str],
        excludes: Sequence[str],
    ) -> None:
        """Find templates in the directories of ``loader`` and on the paths it is given.

        Args:
            loader: The loader whose namespaces name directories.
            project_dir: The directory a relative directory of the loader is in.
            name_patterns: Shell-style patterns a template's file name matches.
            excludes: Directories left out — by name, or by path under the directory searched.
        """
        self._loader = loader
        self._project_dir = Path(project_dir)
        self._name_patterns = tuple(name_patterns)
        self._excludes = frozenset(excludes)

    def refusal(self, filename: str) -> str | None:
        """Return why ``filename`` names nothing to lint; ``None`` when it names something.

        ``filename`` is a file, a directory, or ``@<namespace>`` followed by an optional path
        within each of the namespace's directories. That path stays within them as a template
        name does: one climbing out with ``..``, an absolute one and one holding a NUL byte are
        refused, as the loader refuses them.
        """
        if filename.startswith("@"):
            namespace, _, path = filename[1:].partition("/")
            if not self._loader.get_paths(namespace):
                return f'No template paths configured for "@{namespace}" namespace'
            if _climbs_out(path):
                return (
                    f'"{filename}" reaches outside the directories of the "@{namespace}" namespace.'
                )
            if not self._in_namespace(filename):
                return f'File or directory "{filename}" is not readable.'
            return None
        if not os.access(filename, os.R_OK):
            return f'File or directory "{filename}" is not readable.'
        return None

    def named(self, filenames: Iterable[str]) -> list[Path]:
        """Return the templates every one of ``filenames`` names, each once, in order."""
        return _unique(
            file
            for filename in filenames
            for path in (
                self._in_namespace(filename) if filename.startswith("@") else [Path(filename)]
            )
            for file in self._templates(path)
        )

    def every(self) -> list[Path]:
        """Return the templates of every directory of every namespace, each once, in order.

        A directory registered but not created holds none.
        """
        return _unique(
            file
            for namespace in self._loader.get_namespaces()
            for path in self._loader.get_paths(namespace)
            for file in self._templates(self._project_dir / path)
        )

    def _in_namespace(self, filename: str) -> list[Path]:
        """Return what ``@<namespace>/<path>`` is in each directory of the namespace holding it."""
        namespace, _, path = filename[1:].partition("/")
        candidates = (self._project_dir / root / path for root in self._loader.get_paths(namespace))
        return [candidate for candidate in candidates if candidate.exists()]

    def _templates(self, path: Path) -> Iterator[Path]:
        """Yield ``path`` when it is a file, else the templates under it, sorted."""
        if path.is_file():
            yield path
            return
        # A symbolic link to a directory is never walked into, so one pointing back up the tree
        # cannot make the walk endless.
        for directory, subdirectories, names in path.walk():
            subdirectories[:] = sorted(
                name for name in subdirectories if not self._excluded(directory / name, path)
            )
            yield from (directory / name for name in sorted(names) if self._matches(name))

    def _excluded(self, directory: Path, root: Path) -> bool:
        return (
            directory.name in self._excludes
            or directory.relative_to(root).as_posix() in self._excludes
        )

    def _matches(self, name: str) -> bool:
        return any(fnmatchcase(name, pattern) for pattern in self._name_patterns)


def _unique(files: Iterable[Path]) -> list[Path]:
    return list(dict.fromkeys(files))


def _climbs_out(path: str) -> bool:
    """Tell whether ``path``, joined to a directory, may name something outside it."""
    if "\0" in path or path.startswith("/"):
        return True
    try:
        # The engine's own check: a ".." segment, or a separator other than "/" in one.
        _ = split_template_path(path)
    except TemplateNotFound:
        return True
    return False
