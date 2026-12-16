"""The standard paper sizes Gotenberg knows by name."""

from __future__ import annotations

from enum import StrEnum, unique
from typing import TYPE_CHECKING, Final

from .unit import Unit

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["PaperSize"]


@unique
class PaperSize(StrEnum):
    """A standard paper size Gotenberg knows by name.

    Sent as written here (Gotenberg reads the name in any case), it sets both sides of the page
    at once. Each size also gives its sides, portrait, in the millimetres Gotenberg defines it
    in, so it is a :class:`~xtr_gotenberg.enumeration.PaperSizeInterface` too, and goes wherever
    a width and a height are taken.
    """

    A0 = "A0"
    A1 = "A1"
    A2 = "A2"
    A3 = "A3"
    A4 = "A4"
    A5 = "A5"
    B4 = "B4"
    B5 = "B5"
    LETTER = "Letter"
    LEGAL = "Legal"
    TABLOID = "Tabloid"

    @property
    def width(self) -> float:
        """The width of the paper, portrait, in millimetres."""
        return _SIDES[self][0]

    @property
    def height(self) -> float:
        """The height of the paper, portrait, in millimetres."""
        return _SIDES[self][1]

    @property
    def unit(self) -> Unit:
        """Millimetres, the unit Gotenberg defines every standard size in."""
        return Unit.MILLIMETERS


_SIDES: Final[Mapping[PaperSize, tuple[float, float]]] = {
    PaperSize.A0: (841, 1189),
    PaperSize.A1: (594, 841),
    PaperSize.A2: (420, 594),
    PaperSize.A3: (297, 420),
    PaperSize.A4: (210, 297),
    PaperSize.A5: (148, 210),
    PaperSize.B4: (250, 353),
    PaperSize.B5: (176, 250),
    PaperSize.LETTER: (215.9, 279.4),
    PaperSize.LEGAL: (215.9, 355.6),
    PaperSize.TABLOID: (279.4, 431.8),
}
"""The width and the height of each size, portrait, in millimetres, as Gotenberg defines them."""
