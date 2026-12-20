"""Paths left as they are."""

from __future__ import annotations

from typing import final, override

from .version_strategy_interface import VersionStrategyInterface

__all__ = ["EmptyVersionStrategy"]


@final
class EmptyVersionStrategy(VersionStrategyInterface):
    """Leaves every path as it is.

    For files whose names never change from one deployment to the next and
    that are revalidated rather than cached for good: a favicon, a
    ``robots.txt``, files copied verbatim into the build's output.
    """

    __slots__ = ()

    @override
    async def apply_version(self, path: str) -> str:
        """Return ``path`` unchanged."""
        return path

    @override
    async def version(self, path: str) -> str:
        """Return an empty version."""
        return ""
