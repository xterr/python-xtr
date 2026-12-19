"""The files a package with no manifest hands out: those its patterns match."""

from __future__ import annotations

import posixpath
import re
from fnmatch import fnmatchcase
from typing import Final, final

__all__ = ["AllowList"]

_UNSAFE: Final = re.compile(r"^/|\\|\x00|^[A-Za-z]:")
"""What makes a path point somewhere else than where it is read from.

A leading slash or a drive letter makes it absolute, a backslash separates
directories on some systems, and a NUL ends it early for others.
"""

_PARENT: Final = ".."


@final
class AllowList:
    """Patterns of the paths, relative to a package's root, that may be handed out.

    A Vite build's ``public/`` files keep their names, so no manifest lists
    them: a package serving them names them here instead, as in
    ``("favicon.ico", "robots.txt", "icons/*.svg")``.

    The patterns are :func:`fnmatch.fnmatchcase` patterns, matched against the
    whole path, with the case they are written in: ``*`` matches across
    directories too, and matches a name starting with a dot.
    """

    __slots__ = ("_patterns",)

    def __init__(self, patterns: tuple[str, ...]) -> None:
        """Allow every path one of ``patterns`` matches, and no other."""
        self._patterns = patterns

    def allows(self, path: str) -> bool:
        """Tell whether ``path`` may be handed out.

        It is matched once normalised — ``./icons//logo.svg`` is
        ``icons/logo.svg``. A path that could point outside the root is
        refused whatever the patterns say: one going up a directory, an
        absolute one, one with a backslash, a NUL or a drive letter, and the
        empty path.
        """
        if not path or _UNSAFE.search(path) is not None or _PARENT in path.split("/"):
            return False
        normalised = posixpath.normpath(path)
        return any(fnmatchcase(normalised, pattern) for pattern in self._patterns)
