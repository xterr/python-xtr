"""A logical asset name has no built file behind it."""

from __future__ import annotations

from .asset_error import AssetError

__all__ = ["AssetNotFoundError"]


class AssetNotFoundError(AssetError):
    """A logical asset name has no built file behind it.

    Raised rather than handing back the name unchanged: a URL to a file the
    build never wrote only fails later, in the browser, as a broken page. The
    names that come closest are offered, because the usual cause is a typo or
    a path written relative to the wrong directory.

    Attributes:
        name: The name that was asked for.
        source: Where it was looked up, as a sentence fragment —
            ``the manifest "dist/.vite/manifest.json"``.
        alternatives: The known names closest to ``name``, best first; empty
            when nothing comes close.
    """

    name: str
    source: str
    alternatives: tuple[str, ...]

    def __init__(self, name: str, source: str, alternatives: tuple[str, ...]) -> None:
        """Record the missing name, where it was looked for, and what comes close."""
        self.name = name
        self.source = source
        self.alternatives = alternatives
        message = f'Asset "{name}" not found in {source}.'
        if alternatives:
            quoted = ", ".join(f'"{alternative}"' for alternative in alternatives)
            message += f" Did you mean one of these? {quoted}."
        super().__init__(message)
