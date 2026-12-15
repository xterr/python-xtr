"""The fonts every PDF reader has, which a text stamp is written in."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["StandardFont"]


@unique
class StandardFont(StrEnum):
    """One of the 14 standard fonts every PDF reader has, which a text stamp is written in.

    Western European text stamped in one needs no font file in the PDF; other text takes a font
    installed on the server, of the same family when one has its characters.
    """

    HELVETICA = "Helvetica"
    HELVETICA_BOLD = "Helvetica-Bold"
    HELVETICA_OBLIQUE = "Helvetica-Oblique"
    HELVETICA_BOLD_OBLIQUE = "Helvetica-BoldOblique"
    TIMES_ROMAN = "Times-Roman"
    TIMES_BOLD = "Times-Bold"
    TIMES_ITALIC = "Times-Italic"
    TIMES_BOLD_ITALIC = "Times-BoldItalic"
    COURIER = "Courier"
    COURIER_BOLD = "Courier-Bold"
    COURIER_OBLIQUE = "Courier-Oblique"
    COURIER_BOLD_OBLIQUE = "Courier-BoldOblique"
    SYMBOL = "Symbol"
    ZAPF_DINGBATS = "ZapfDingbats"
