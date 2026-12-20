"""One version, the same for every file."""

from __future__ import annotations

from typing import final, override

from .version_strategy_interface import VersionStrategyInterface

__all__ = ["StaticVersionStrategy"]


@final
class StaticVersionStrategy(VersionStrategyInterface):
    """Adds one version, the same for every file, to every path.

    For files a build does not name after their content: change the version
    at each deployment and every URL changes with it, so browsers fetch the
    new files instead of the ones they kept.

    A leading ``/`` stays in front of the whole result, whatever the format
    puts first, so a root-relative path stays root-relative; a ``#fragment``
    is put back after the version, where a browser still finds it.
    """

    __slots__ = ("_version", "_version_format")

    def __init__(self, version: str, version_format: str = "{path}?{version}") -> None:
        """Version every path with ``version``.

        Args:
            version: The version every path gets, ``v42`` or a release tag.
            version_format: A :meth:`str.format` template with the named
                fields ``path`` and ``version``. The default adds the version
                as a query; ``"{version}/{path}"`` makes it a directory.
        """
        self._version = version
        self._version_format = version_format

    @override
    async def apply_version(self, path: str) -> str:
        """Return ``path`` laid out by the format, its leading slash and fragment kept."""
        location, hash_sign, fragment = path.partition("#")
        versioned = self._version_format.format(path=location.lstrip("/"), version=self._version)
        if location.startswith("/"):
            versioned = f"/{versioned}"
        return f"{versioned}{hash_sign}{fragment}"

    @override
    async def version(self, path: str) -> str:
        """Return the version every path gets."""
        return self._version
