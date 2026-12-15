"""How a PDF reader lays out the pages of a converted document."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["PageLayout"]


@unique
class PageLayout(StrEnum):
    """How a PDF reader lays out the pages of a document LibreOffice converted."""

    DEFAULT = "default"
    SINGLE_PAGE = "singlePage"
    ONE_COLUMN = "oneColumn"
    TWO_COLUMN_RIGHT = "twoColumnRight"
    """Two columns, the first page on the right; LibreOffice cannot put it on the left."""
