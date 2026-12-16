"""The PDF/A conformances LibreOffice writes a converted document in."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["NativePdfa"]


@unique
class NativePdfa(StrEnum):
    """A PDF/A conformance LibreOffice writes a converted document in, as it exports it.

    Only the levels LibreOffice exports itself; the remediation stage reaches the other PDF/A
    levels, from any PDF.
    """

    PDF_A_1B = "PDF/A-1b"
    PDF_A_2B = "PDF/A-2b"
    PDF_A_3B = "PDF/A-3b"
    PDF_A_4 = "PDF/A-4"
