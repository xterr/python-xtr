"""Assets served from other hosts — a content delivery network."""

from __future__ import annotations

import re
import zlib
from typing import TYPE_CHECKING, Final, final, override

from ._absolute_url import is_absolute_url
from .exception import InvalidArgumentError
from .package_interface import PackageInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .context.context_interface import ContextInterface
    from .version_strategy.version_strategy_interface import VersionStrategyInterface

__all__ = ["UrlPackage"]

_BASE_URL: Final = re.compile(r"^(?:[a-z][a-z0-9+.-]*:)?//[^/]", re.IGNORECASE)
"""A scheme followed by a host — ``https://cdn.example.com`` — or a host behind ``//``."""

_SECURE_BASE_URL: Final = re.compile(r"^(?:https:)?//", re.IGNORECASE)
"""A base URL a page served over HTTPS can load from: HTTPS, or the page's own scheme."""


@final
class UrlPackage(PackageInterface):
    """Places versioned asset paths under one of several base URLs.

    The URL of ``app.css`` in a package at ``https://cdn.example.com/build``
    is ``https://cdn.example.com/build/app.css``. With several base URLs —
    hosts a browser fetches from in parallel — each path always gets the same
    one, picked by a checksum of the path, so a browser that cached a file
    from one host finds it there again on the next page.

    When the page is served securely, only the ``https://`` and ``//`` base
    URLs are picked from, if there are any: a browser refuses to load a
    script over plain HTTP into a secure page.

    A version strategy that returns a URL of its own is not overruled, and a
    URL of its own passes through untouched, so a path must never come from
    a request or a user.
    """

    __slots__ = ("_base_urls", "_context", "_secure_base_urls", "_version_strategy")

    def __init__(
        self,
        base_urls: Sequence[str],
        version_strategy: VersionStrategyInterface,
        context: ContextInterface,
    ) -> None:
        """Place paths under ``base_urls``, versioned by ``version_strategy``.

        Args:
            base_urls: At least one URL naming a host, with a scheme or
                starting with ``//``; a trailing ``/`` is dropped.
            version_strategy: How each path is versioned.
            context: Says whether the page is served securely.

        Raises:
            InvalidArgumentError: When no base URL is given, a single string
                is given instead of a sequence of them, or one of them names
                no host.
        """
        if isinstance(base_urls, str):
            raise InvalidArgumentError(
                f'expected a sequence of base URLs, got the string "{base_urls}"'
            )
        if not base_urls:
            raise InvalidArgumentError("an asset package needs at least one base URL")
        for base_url in base_urls:
            if _BASE_URL.match(base_url) is None:
                raise InvalidArgumentError(
                    f'the base URL "{base_url}" names no host: start it with a scheme and'
                    ' "//", as in "https://cdn.example.com", or with "//"'
                )
        self._base_urls = tuple(base_url.rstrip("/") for base_url in base_urls)
        self._secure_base_urls = tuple(
            base_url for base_url in self._base_urls if _SECURE_BASE_URL.match(base_url)
        )
        self._version_strategy = version_strategy
        self._context = context

    @override
    async def url(self, path: str) -> str:
        """Return ``path`` versioned and placed under one of the base URLs."""
        if is_absolute_url(path):
            return path
        versioned = await self._version_strategy.apply_version(path)
        if is_absolute_url(versioned):
            return versioned
        return await self._placed(path, versioned)

    @override
    async def version(self, path: str) -> str:
        """Return the version the strategy gives ``path``."""
        return await self._version_strategy.version(path)

    @override
    async def base_url(self, path: str) -> str:
        """Return ``path`` placed under one of the base URLs, never versioned."""
        if is_absolute_url(path):
            return path
        return await self._placed(path, path)

    async def _placed(self, path: str, located: str) -> str:
        """Return ``located`` under the base URL ``path`` picks.

        The pick reads ``path`` without its fragment, so ``icons.svg#home``
        comes from the same host as ``icons.svg``.
        """
        base_urls = self._base_urls
        if self._secure_base_urls and await self._context.is_secure():
            base_urls = self._secure_base_urls
        name = path.partition("#")[0]
        base_url = base_urls[zlib.crc32(name.encode()) % len(base_urls)]
        return f"{base_url}/{located.removeprefix('/')}"
