"""Turning an asset path into one that changes when the file does.

:class:`ManifestVersionStrategy` uses the file a build named after its
content, :class:`StaticVersionStrategy` one version for every file, and
:class:`EmptyVersionStrategy` leaves paths alone.
"""

from __future__ import annotations

from .empty_version_strategy import EmptyVersionStrategy
from .manifest_version_strategy import ManifestVersionStrategy
from .static_version_strategy import StaticVersionStrategy
from .version_strategy_interface import VersionStrategyInterface

__all__ = [
    "EmptyVersionStrategy",
    "ManifestVersionStrategy",
    "StaticVersionStrategy",
    "VersionStrategyInterface",
]
