"""The name of every template file the loader can find."""

from __future__ import annotations

# Read at runtime: the container builds the iterator from its signature.
from collections.abc import Iterator, Sequence  # noqa: TC003
from fnmatch import fnmatchcase
from pathlib import PurePosixPath
from typing import final

from .loader import FilesystemLoader  # noqa: TC001 — read at runtime, as above

__all__ = ["TemplateIterator"]


@final
class TemplateIterator:
    """Names every template file of a loader, each file once.

    A file whose name matches one of the patterns is a template. One file is often reachable
    under several names — a bundle's template under ``@<bundle>/`` and ``@!<bundle>/``, an
    application's override under ``@<bundle>/`` and under its path in the default directory —
    and it is named once, by the name it is most likely rendered by: its namespace's before
    its path, and the bundle-only ``@!`` name last.

    The directories are read each time it is iterated, never when it is built.
    """

    __slots__ = ("_loader", "_name_patterns")

    def __init__(self, loader: FilesystemLoader, name_patterns: Sequence[str]) -> None:
        """Name the templates of ``loader`` whose file name matches one of ``name_patterns``.

        Args:
            loader: The loader whose directories are searched.
            name_patterns: Shell-style patterns, such as ``"*.j2"``, matched against the file
                name alone, case-sensitively.
        """
        self._loader = loader
        self._name_patterns = tuple(name_patterns)

    def __iter__(self) -> Iterator[str]:
        """Yield the name of each template file: namespaced names first, each in name order."""
        named: set[str] = set()
        for name in sorted(self._loader.list_templates(), key=_rank):
            if not self._matches(PurePosixPath(name).name):
                continue
            filename = self._loader.find_template(name)
            if filename is not None and filename not in named:
                named.add(filename)
                yield name

    def _matches(self, file_name: str) -> bool:
        return any(fnmatchcase(file_name, pattern) for pattern in self._name_patterns)


def _rank(name: str) -> tuple[int, str]:
    """Order a namespace's names first, then plain paths, then the bundle-only ``@!`` names."""
    if name.startswith("@!"):
        return 2, name
    if name.startswith("@"):
        return 0, name
    return 1, name
