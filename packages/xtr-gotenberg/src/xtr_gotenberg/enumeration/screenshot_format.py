"""The image formats a screenshot is taken in."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["ScreenshotFormat"]


@unique
class ScreenshotFormat(StrEnum):
    """The image format a screenshot is taken in; only JPEG reads the quality sent with it."""

    PNG = "png"
    JPEG = "jpeg"
    WEBP = "webp"
