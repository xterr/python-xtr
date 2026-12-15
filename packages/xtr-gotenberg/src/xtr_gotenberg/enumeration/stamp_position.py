"""Where on a page a stamp is placed."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["StampPosition"]


@unique
class StampPosition(StrEnum):
    """Where on a page a stamp is placed, against the page as a viewer shows it.

    Left unset, the stamp's x and y place it instead.
    """

    CENTER = "center"
    TOP_LEFT = "top-left"
    TOP = "top"
    TOP_RIGHT = "top-right"
    LEFT = "left"
    RIGHT = "right"
    BOTTOM_LEFT = "bottom-left"
    BOTTOM = "bottom"
    BOTTOM_RIGHT = "bottom-right"
