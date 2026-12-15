"""How far a PDF reader zooms a converted document when it opens it."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["Magnification"]


@unique
class Magnification(StrEnum):
    """How far a PDF reader zooms a document LibreOffice converted, when it opens it.

    ``ZOOM`` uses the zoom, in percent, sent alongside; the others fit the page to the window.
    """

    DEFAULT = "default"
    FIT_WINDOW = "fitWindow"
    FIT_WIDTH = "fitWidth"
    FIT_VISIBLE = "fitVisible"
    ZOOM = "zoom"
