"""Where the version of the Gotenberg server comes from."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_gotenberg.value_object.version import Version

__all__ = ["VersionFetcherInterface"]


@runtime_checkable
class VersionFetcherInterface(Protocol):
    """Says which Gotenberg release the requests go to.

    Asked when a document is about to be made, never when a builder is set up, so building
    one costs no request — and an application that names its server's version in its
    configuration costs none at all.
    """

    async def get(self) -> Version:
        """Return the version of the Gotenberg server.

        Returns:
            The release the server runs.
        """
        ...
