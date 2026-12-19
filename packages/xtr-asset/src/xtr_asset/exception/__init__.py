"""Every error this library raises.

All of them derive from :class:`AssetError`, so one ``except`` catches
anything resolving or delivering an asset can go wrong with, and a narrower
one handles a single cause.
"""

from __future__ import annotations

from .asset_error import AssetError
from .asset_not_found_error import AssetNotFoundError
from .manifest_error import ManifestError

__all__ = [
    "AssetError",
    "AssetNotFoundError",
    "ManifestError",
]
