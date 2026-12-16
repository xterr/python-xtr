"""The image formats the pages of a PDF are rendered in."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["RenderFormat"]


@unique
class RenderFormat(StrEnum):
    """The image format the pages of a PDF are rendered in; only JPEG takes a quality."""

    PNG = "png"
    JPEG = "jpeg"
