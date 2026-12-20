"""Assets addressed by their versioned path alone."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from ._absolute_url import is_absolute_url
from .package_interface import PackageInterface

if TYPE_CHECKING:
    from .version_strategy.version_strategy_interface import VersionStrategyInterface

__all__ = ["Package"]


@final
class Package(PackageInterface):
    """Versions an asset path and places it nowhere in particular.

    The URL is the versioned path itself, relative to whatever page it ends
    up in. For assets whose place the version strategy already decides — or
    whose URLs a template puts under a path of its own.

    A URL of its own — with a scheme, or starting with ``//`` — passes through
    untouched, so a path must never come from a request or a user.
    """

    __slots__ = ("_version_strategy",)

    def __init__(self, version_strategy: VersionStrategyInterface) -> None:
        """Version paths with ``version_strategy``."""
        self._version_strategy = version_strategy

    @override
    async def url(self, path: str) -> str:
        """Return ``path`` versioned, or untouched when it is a URL of its own."""
        if is_absolute_url(path):
            return path
        return await self._version_strategy.apply_version(path)

    @override
    async def version(self, path: str) -> str:
        """Return the version the strategy gives ``path``."""
        return await self._version_strategy.version(path)

    @override
    async def base_url(self, path: str) -> str:
        """Return ``path`` itself: this package places a path nowhere."""
        return path
