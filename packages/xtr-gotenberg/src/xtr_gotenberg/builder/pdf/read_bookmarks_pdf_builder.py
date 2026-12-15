"""The builder reading the bookmarks of each PDF."""

from __future__ import annotations

from typing import final, override

from ._read_route import ReadRouteBuilder

__all__ = ["ReadBookmarksPdfBuilder"]


@final
class ReadBookmarksPdfBuilder(ReadRouteBuilder):
    """Reads the bookmarks — the outline — of each PDF.

    Sends to ``forms/pdf/bookmarks``; ``generate()`` hands back the bookmarks found, keyed by
    the name of each PDF, as a list that is empty for a PDF holding none.
    """

    @property
    @override
    def _endpoint(self) -> str:
        """The route reading the bookmarks of each PDF."""
        return "forms/pdf/bookmarks"
