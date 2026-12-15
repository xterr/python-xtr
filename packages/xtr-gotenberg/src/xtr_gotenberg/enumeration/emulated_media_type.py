"""The CSS media type Chromium renders a page for."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["EmulatedMediaType"]


@unique
class EmulatedMediaType(StrEnum):
    """The CSS media type Chromium renders a page for: its ``@media`` rules follow it."""

    SCREEN = "screen"
    PRINT = "print"
