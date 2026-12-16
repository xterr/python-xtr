"""Where an asset the application names by a short path is on disk."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, final

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage._option_checks import is_http_url

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["AssetBaseDirFormatter"]


@final
class AssetBaseDirFormatter:
    """Finds an asset — an image, a font, a style sheet — in the application's asset directories.

    A page names its assets by short paths, such as ``img/logo.png``; they are looked for in
    each asset directory in turn, and the first one holding such a file wins, so a theme
    directory listed first overrides the defaults listed after it. An asset directory given
    as a relative path is read from the project directory.

    Making a formatter reads nothing. :meth:`resolve` looks at the file system, on the thread
    it is called from: from a coroutine, call it through :func:`asyncio.to_thread`, so a slow
    disk never holds up the event loop.
    """

    __slots__ = ("_base_dirs",)

    def __init__(
        self, project_dir: str | os.PathLike[str], base_dirs: Sequence[str | os.PathLike[str]]
    ) -> None:
        """Look for assets in ``base_dirs``, in that order.

        Args:
            project_dir: The application's directory, which a relative asset directory is
                read from.
            base_dirs: The asset directories, searched in this order.
        """
        project = Path(project_dir)
        # Joining an absolute directory to the project directory gives the directory itself.
        self._base_dirs: tuple[Path, ...] = tuple(project / base_dir for base_dir in base_dirs)

    def resolve(self, path: str | os.PathLike[str]) -> str:
        """Return where the asset ``path`` names is.

        An ``http`` or ``https`` URL is handed back as it is, and nothing is read for it: a
        page loads it itself. An absolute path is handed back as it is too, once it is known
        to be a file. A relative path is looked for in each asset directory in turn.

        Args:
            path: The asset: a URL, an absolute path, or a path relative to the asset
                directories.

        Returns:
            The URL, or the absolute path of the file.

        Raises:
            InvalidBuilderConfigurationError: When no file is found where ``path`` says.
        """
        named = os.fspath(path)
        if is_http_url(named):
            return named
        asset = Path(named)
        # What is looked for is a file — a page, a header, an image, a font — so the errors
        # say file, whichever it is.
        if asset.is_absolute():
            if asset.is_file():
                return str(asset)
            raise InvalidBuilderConfigurationError(f"No file is at {named!r}")
        for base_dir in self._base_dirs:
            candidate = base_dir / asset
            if candidate.is_file():
                return str(candidate)
        searched = (
            ", ".join(repr(str(base_dir)) for base_dir in self._base_dirs)
            or "none: no asset directory is configured"
        )
        raise InvalidBuilderConfigurationError(
            f"The file {named!r} is in no asset directory; searched: {searched}"
        )
