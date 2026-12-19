"""Where the application is being served from, as asset URLs need to know."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["ContextInterface"]


@runtime_checkable
class ContextInterface(Protocol):
    """Where the application is being served from, as asset URLs need to know.

    An application served under a path — behind a proxy at ``/shop`` — must
    put that path in front of every asset URL, and a page served over HTTPS
    must not load its assets over plain HTTP. Both are asked at each URL,
    because one context answers for every request, and for work done outside
    any request.
    """

    async def base_path(self) -> str:
        """Return the path the application is served under, ``""`` at the root."""
        ...

    async def is_secure(self) -> bool:
        """Return whether the page the URLs end up in is served over a secure connection."""
        ...
