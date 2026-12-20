"""Reading the manifest a build writes beside the files it built.

A build names each file after its content, so the names change with every
build; the manifest maps the names a template knows to the ones on disk.
:class:`ViteManifest` reads a Vite manifest with its graph of imports, and
:class:`FlatManifest` a plain map of names to files.
"""

from __future__ import annotations

from .flat_manifest import FlatManifest
from .manifest_entry import ManifestEntry
from .manifest_interface import ManifestInterface
from .vite_manifest import ViteManifest

__all__ = [
    "FlatManifest",
    "ManifestEntry",
    "ManifestInterface",
    "ViteManifest",
]
