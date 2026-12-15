"""What a PDF reader shows beside a converted document when it opens it."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["InitialView"]


@unique
class InitialView(StrEnum):
    """What a PDF reader shows beside a document LibreOffice converted, when it opens it."""

    DEFAULT = "default"
    OUTLINE = "outline"
    THUMBNAILS = "thumbnails"
