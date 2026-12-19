"""The URLs and tags of the files a frontend build wrote, and their delivery.

A build tool writes each file under a name carrying its content hash, and a
manifest mapping the name a template knows to the name on disk. This package
reads that manifest so a template asks for ``app.css`` and gets the URL of the
file the build actually wrote — and, where no web server sits in front, hands
the built files to the browser from the application itself.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from .exception import AssetError, AssetNotFoundError, ManifestError
from .manifest import FlatManifest, ManifestEntry, ManifestInterface, ViteManifest
from .version_strategy import (
    EmptyVersionStrategy,
    ManifestVersionStrategy,
    StaticVersionStrategy,
    VersionStrategyInterface,
)

try:
    __version__ = version("xtr-asset")
except PackageNotFoundError:  # pragma: no cover
    # Running from a source tree or a vendored copy, with no installed
    # metadata to read. Having no version is better than refusing to import.
    __version__ = "0+unknown"

__all__ = [
    "AssetError",
    "AssetNotFoundError",
    "EmptyVersionStrategy",
    "FlatManifest",
    "ManifestEntry",
    "ManifestError",
    "ManifestInterface",
    "ManifestVersionStrategy",
    "StaticVersionStrategy",
    "VersionStrategyInterface",
    "ViteManifest",
    "__version__",
]
