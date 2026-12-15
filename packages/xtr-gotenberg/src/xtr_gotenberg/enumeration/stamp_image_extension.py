"""The extensions of the images Gotenberg stamps on a page."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["StampImageExtension"]


@unique
class StampImageExtension(StrEnum):
    """The extension of an image Gotenberg stamps on a page.

    Gotenberg tells the image's type by its extension, in any case, so an image with any other
    is refused.
    """

    PNG = ".png"
    JPG = ".jpg"
    JPEG = ".jpeg"
