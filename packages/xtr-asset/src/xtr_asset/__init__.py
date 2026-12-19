"""The URLs and tags of the files a frontend build wrote, and their delivery.

A build tool writes each file under a name carrying its content hash, and a
manifest mapping the name a template knows to the name on disk. This package
reads that manifest so a template asks for ``app.css`` and gets the URL of the
file the build actually wrote — and, where no web server sits in front, hands
the built files to the browser from the application itself.
"""

from __future__ import annotations

from importlib import metadata

from .allow_list import AllowList
from .cache_policy import CachePolicy
from .context import ContextInterface, NullContext, RequestContext
from .entry import DevServer, EntryTagRenderer, RenderedTags, Tag
from .exception import (
    AssetError,
    AssetNotFoundError,
    EntryNotFoundError,
    InvalidArgumentError,
    InvalidConfigurationError,
    ManifestError,
    PackageNotFoundError,
)
from .manifest import FlatManifest, ManifestEntry, ManifestInterface, ViteManifest
from .package import Package
from .package_interface import PackageInterface
from .packages import Packages
from .path_package import PathPackage
from .responder import AssetResponder
from .storage_package import StoragePackage
from .url_package import UrlPackage
from .version_strategy import (
    EmptyVersionStrategy,
    ManifestVersionStrategy,
    StaticVersionStrategy,
    VersionStrategyInterface,
)

try:
    __version__ = metadata.version("xtr-asset")
# Read through the module: this package has a PackageNotFoundError of its own.
except metadata.PackageNotFoundError:  # pragma: no cover
    # Running from a source tree or a vendored copy, with no installed
    # metadata to read. Having no version is better than refusing to import.
    __version__ = "0+unknown"

__all__ = [
    "AllowList",
    "AssetError",
    "AssetNotFoundError",
    "AssetResponder",
    "CachePolicy",
    "ContextInterface",
    "DevServer",
    "EmptyVersionStrategy",
    "EntryNotFoundError",
    "EntryTagRenderer",
    "FlatManifest",
    "InvalidArgumentError",
    "InvalidConfigurationError",
    "ManifestEntry",
    "ManifestError",
    "ManifestInterface",
    "ManifestVersionStrategy",
    "NullContext",
    "Package",
    "PackageInterface",
    "PackageNotFoundError",
    "Packages",
    "PathPackage",
    "RenderedTags",
    "RequestContext",
    "StaticVersionStrategy",
    "StoragePackage",
    "Tag",
    "UrlPackage",
    "VersionStrategyInterface",
    "ViteManifest",
    "__version__",
]
