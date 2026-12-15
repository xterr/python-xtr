"""Where the files a page loads — images, fonts, style sheets — are found.

A page names its assets by short paths; :class:`AssetBaseDirFormatter` finds each in the
application's asset directories, so a builder uploads the file beside the page.
"""

from __future__ import annotations

from .asset_base_dir_formatter import AssetBaseDirFormatter

__all__ = ["AssetBaseDirFormatter"]
