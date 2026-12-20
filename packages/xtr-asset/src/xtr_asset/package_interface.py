"""What turns an asset path into the URL a browser fetches it from."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["PackageInterface"]


@runtime_checkable
class PackageInterface(Protocol):
    """A group of assets served from one place and versioned one way.

    A path that already is a URL of its own — one with a scheme, ``data:`` and
    ``mailto:`` included, or starting with ``//`` — is handed back untouched,
    so it can point anywhere at all. Never pass a path taken from a request
    or from a user: it is not checked, only addressed.
    """

    async def url(self, path: str) -> str:
        """Return the URL of ``path``, versioned and placed where the package serves it.

        Raises:
            AssetError: When the package's version strategy cannot version
                ``path``.
        """
        ...

    async def version(self, path: str) -> str:
        """Return the version of ``path`` alone.

        Raises:
            AssetError: When the package's version strategy cannot version
                ``path``.
        """
        ...

    async def base_url(self, path: str) -> str:
        """Return the URL of ``path`` placed where the package serves it, never versioned.

        For a path that already is the built file — one a manifest named —
        which versioning would look up a second time.
        """
        ...
