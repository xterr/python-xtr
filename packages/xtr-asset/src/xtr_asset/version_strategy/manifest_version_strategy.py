"""The file a build wrote, as its manifest says."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .version_strategy_interface import VersionStrategyInterface

if TYPE_CHECKING:
    from xtr_asset.manifest.manifest_interface import ManifestInterface

__all__ = ["ManifestVersionStrategy"]


@final
class ManifestVersionStrategy(VersionStrategyInterface):
    """Replaces a path with the file a build wrote for it, as its manifest says.

    The build names each file after its content, so the file is its own
    version: it changes exactly when the content does, and a browser may keep
    it for good.

    A path is looked up exactly as given — no slash trimmed, no directory
    guessed — so it is a key of the manifest, ``src/main.ts`` for a Vite one.
    A ``#fragment`` is part of the key when the manifest holds it that way;
    otherwise the path is looked up without it and the fragment is put back
    after the file.
    """

    __slots__ = ("_manifest",)

    def __init__(self, manifest: ManifestInterface) -> None:
        """Version paths by looking them up in ``manifest``."""
        self._manifest = manifest

    @override
    async def apply_version(self, path: str) -> str:
        """Return the file the build wrote for ``path``, its fragment after it.

        Raises:
            AssetNotFoundError: When the manifest has no such path.
            ManifestError: When the manifest cannot be read.
        """
        file, fragment = await self._resolve(path)
        return f"{file}{fragment}"

    @override
    async def version(self, path: str) -> str:
        """Return the file the build wrote for ``path``, without its fragment.

        Raises:
            AssetNotFoundError: When the manifest has no such path.
            ManifestError: When the manifest cannot be read.
        """
        file, _ = await self._resolve(path)
        return file

    async def _resolve(self, path: str) -> tuple[str, str]:
        """Return the file of ``path`` and the fragment to put back after it."""
        name, hash_sign, fragment = path.partition("#")
        if hash_sign and path not in await self._manifest.entries():
            return (await self._manifest.entry(name)).file, f"{hash_sign}{fragment}"
        return (await self._manifest.entry(path)).file, ""
