"""Tags are asked for an entry point the build does not have."""

from __future__ import annotations

from .asset_not_found_error import AssetNotFoundError

__all__ = ["EntryNotFoundError"]


class EntryNotFoundError(AssetNotFoundError):
    """Tags are asked for an entry point the build does not have.

    A name the manifest knows only as a shared chunk, a lazily loaded module
    or an image is no entry point either: a page loads an entry point, and
    the entry point loads the rest. The entry points the build does have are
    offered, closest first, because there are few of them and the usual
    cause is a typo or a source file the build was never told about.
    """
