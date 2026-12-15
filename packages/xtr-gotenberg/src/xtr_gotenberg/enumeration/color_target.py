"""The color spaces the colors of a PDF are converted to."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["ColorTarget"]


@unique
class ColorTarget(StrEnum):
    """The color space the colors of a PDF are converted to.

    ``OUTPUT_INTENT`` converts to the space of the profile the PDF's output intent names, as a
    printer expecting that profile needs.
    """

    CMYK = "cmyk"
    RGB = "rgb"
    GRAY = "gray"
    OUTPUT_INTENT = "output-intent"
