"""An asset package is asked for by a name nothing is registered under."""

from __future__ import annotations

from .asset_error import AssetError

__all__ = ["PackageNotFoundError"]


class PackageNotFoundError(AssetError):
    """An asset package is asked for by a name nothing is registered under.

    Raised rather than falling back to the default package: a URL resolved
    against the wrong package points at the wrong host or directory, and only
    fails later, in the browser. The names that are registered are listed,
    because the usual cause is a typo in a template.

    Attributes:
        name: The name that was asked for.
        known_names: Every name a package is registered under, sorted; empty
            when only the default package exists.
    """

    name: str
    known_names: tuple[str, ...]

    def __init__(self, name: str, known_names: tuple[str, ...]) -> None:
        """Record the missing name and the names that are registered."""
        self.name = name
        self.known_names = known_names
        message = f'Asset package "{name}" not found.'
        if known_names:
            quoted = ", ".join(f'"{known_name}"' for known_name in known_names)
            message += f" Known packages: {quoted}."
        else:
            message += " No package is named."
        super().__init__(message)
