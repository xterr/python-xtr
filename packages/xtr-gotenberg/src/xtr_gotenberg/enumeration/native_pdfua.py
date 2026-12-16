"""The PDF/UA conformance LibreOffice writes a converted document in."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["NativePdfua"]


@unique
class NativePdfua(StrEnum):
    """The PDF/UA (accessible PDF) conformance LibreOffice writes a converted document in."""

    PDF_UA_1 = "PDF/UA-1"
