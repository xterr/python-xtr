"""A build manifest could not be read."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .asset_error import AssetError

if TYPE_CHECKING:
    from pathlib import Path

__all__ = ["ManifestError"]


class ManifestError(AssetError):
    """A build manifest could not be read.

    The file is missing — usually because the assets were never built, or a
    build is emptying its output directory right now — or it holds something
    other than the map a build writes. Either way no asset of the package can
    be resolved, so this is raised at the first lookup instead of each name
    being reported missing one by one.

    It is raised too when what is asked of a package needs a manifest the
    package was never given one of, such as the tags of an entry point.

    Attributes:
        path: The manifest file; ``None`` when there is none to read.
        reason: What is wrong with it.
    """

    path: Path | None
    reason: str

    def __init__(self, path: Path | None, reason: str) -> None:
        """Record the manifest, if there is one, and what is wrong with it."""
        self.path = path
        self.reason = reason
        if path is None:
            super().__init__(f"No manifest to read: {reason}.")
        else:
            super().__init__(f'Cannot read the manifest "{path}": {reason}.')
