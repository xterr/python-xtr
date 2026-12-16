"""The resolutions LibreOffice reduces the images of a converted document to."""

from __future__ import annotations

from enum import IntEnum, unique

__all__ = ["ImageResolutionDpi"]


@unique
class ImageResolutionDpi(IntEnum):
    """A resolution, in dots per inch, LibreOffice reduces the images of a document to.

    Gotenberg takes these and no other, so a smaller file is asked for in one of these steps.
    """

    DPI_75 = 75
    DPI_150 = 150
    DPI_300 = 300
    DPI_600 = 600
    DPI_1200 = 1200
