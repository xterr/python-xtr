"""The files a page loads — images, fonts, style sheets — uploaded beside it."""

from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING, Final, Self

from xtr_gotenberg.builder.behavior._upload import upload
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

from ._part_behavior import PartBehavior

if TYPE_CHECKING:
    import os
    from collections.abc import Mapping

    from xtr_http_client_contracts import MultipartFile

__all__ = ["AssetBehavior"]

_ASSETS: Final = "assets"


class AssetBehavior(PartBehavior, ABC):
    """Assets sent under ``files``, each under its own name, which the page links them by.

    An asset is named by a path relative to the application's asset directories, or by an
    absolute one. It is found as it is given — finding it looks at the file system, on the
    calling thread: from a coroutine, call these setters through :func:`asyncio.to_thread` —
    and read only as the request goes out. A URL is no asset: the page loads it itself.
    """

    def assets(self, *paths: str | os.PathLike[str]) -> Self:
        """Give the assets the page loads, in place of any given before.

        Args:
            *paths: Each asset's path. None at all sends no asset.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When an asset is a URL, cannot be found, or
                shares its name with another — the page could not tell them apart. The assets
                given before are then kept.
        """
        added: dict[str, MultipartFile] = {}
        for path in paths:
            asset = self._asset(added, path)
            added[asset.filename] = asset
        self._set_parts(_ASSETS, added)
        return self

    def add_asset(self, path: str | os.PathLike[str]) -> Self:
        """Add an asset the page loads to those given before; one given already is kept once.

        Args:
            path: The asset's path.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When the asset is a URL, cannot be found, or
                shares its name with another asset.
        """
        held = self._parts_in(_ASSETS)
        asset = self._asset(held, path)
        self._set_parts(_ASSETS, {**held, asset.filename: asset})
        return self

    def _asset(self, held: Mapping[str, object], path: str | os.PathLike[str]) -> MultipartFile:
        """Return the asset at ``path``, as sent beside ``held``, the assets kept so far.

        Raises:
            InvalidBuilderConfigurationError: When it cannot be found, or another asset of
                ``held`` is sent under its name.
        """
        asset = upload(self._existing_file(path))
        if held.get(asset.filename, asset) != asset:
            raise InvalidBuilderConfigurationError(
                f"Another asset is uploaded as {asset.filename!r}, and the page links each by its "
                f"name: give {str(asset.content)!r} a name of its own"
            )
        return asset
