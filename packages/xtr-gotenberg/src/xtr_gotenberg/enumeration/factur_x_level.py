"""The Factur-X levels an electronic invoice is written at."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["FacturXLevel"]


@unique
class FacturXLevel(StrEnum):
    """A Factur-X level: how much of the invoice its embedded XML data carries.

    The level the XML file declares, sent alongside it when a PDF is remediated to Factur-X.
    """

    MINIMUM = "MINIMUM"
    BASIC_WL = "BASIC WL"
    BASIC = "BASIC"
    EN_16931 = "EN 16931"
    EXTENDED = "EXTENDED"
    XRECHNUNG = "XRECHNUNG"
