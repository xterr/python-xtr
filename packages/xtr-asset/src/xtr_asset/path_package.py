"""Assets served by the application itself, under one path."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from ._absolute_url import is_absolute_url
from .package_interface import PackageInterface

if TYPE_CHECKING:
    from .context.context_interface import ContextInterface
    from .version_strategy.version_strategy_interface import VersionStrategyInterface

__all__ = ["PathPackage"]


@final
class PathPackage(PackageInterface):
    """Places versioned asset paths under one path of the application's own host.

    The URL of ``app.css`` in a package at ``/build`` is ``/build/app.css``,
    behind the path the application itself is served under, as the context
    says — ``/shop/build/app.css`` behind a proxy at ``/shop``.

    A path starting with ``/`` is already placed and is only versioned, and a
    version strategy that places the path itself — returning one starting
    with ``/``, or a URL of its own — is not overruled. A URL of its own passes
    through untouched, so a path must never come from a request or a user.
    """

    __slots__ = ("_base_path", "_context", "_version_strategy")

    def __init__(
        self,
        base_path: str,
        version_strategy: VersionStrategyInterface,
        context: ContextInterface,
    ) -> None:
        """Place paths under ``base_path``, versioned by ``version_strategy``.

        Args:
            base_path: The directory the assets are served from, from the
                application's root; ``build``, ``/build`` and ``/build/``
                all mean the same, and ``""`` is the root itself.
            version_strategy: How each path is versioned.
            context: Where the application itself is served from.
        """
        trimmed = base_path.strip("/")
        self._base_path = f"/{trimmed}/" if trimmed else "/"
        self._version_strategy = version_strategy
        self._context = context

    @override
    async def url(self, path: str) -> str:
        """Return ``path`` versioned and placed under the base path."""
        if is_absolute_url(path):
            return path
        versioned = await self._version_strategy.apply_version(path)
        if path.startswith("/") or versioned.startswith("/") or is_absolute_url(versioned):
            return versioned
        return await self._placed(versioned)

    @override
    async def version(self, path: str) -> str:
        """Return the version the strategy gives ``path``."""
        return await self._version_strategy.version(path)

    @override
    async def base_url(self, path: str) -> str:
        """Return ``path`` placed under the base path, never versioned."""
        if path.startswith("/") or is_absolute_url(path):
            return path
        return await self._placed(path)

    async def _placed(self, path: str) -> str:
        """Return ``path`` behind the application's base path and this package's."""
        application_base_path = (await self._context.base_path()).rstrip("/")
        return f"{application_base_path}{self._base_path}{path}"
