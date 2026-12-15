"""The conformance profiles a PDF is remediated to, or validated against."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["RemediationProfile"]


@unique
class RemediationProfile(StrEnum):
    """A conformance profile a PDF is remediated to, or validated against.

    A pair is taken too: PDF/A-1 to PDF/A-3 or Factur-X with PDF/UA-1, PDF/A-4 with PDF/UA-2.
    """

    PDF_A_1A = "PDF/A-1a"
    PDF_A_1B = "PDF/A-1b"
    PDF_A_2A = "PDF/A-2a"
    PDF_A_2B = "PDF/A-2b"
    PDF_A_2U = "PDF/A-2u"
    PDF_A_3A = "PDF/A-3a"
    PDF_A_3B = "PDF/A-3b"
    PDF_A_3U = "PDF/A-3u"
    PDF_A_4 = "PDF/A-4"
    PDF_A_4E = "PDF/A-4e"
    PDF_A_4F = "PDF/A-4f"
    PDF_UA_1 = "PDF/UA-1"
    PDF_UA_2 = "PDF/UA-2"
    FACTUR_X = "Factur-X"
    """An electronic invoice: a PDF/A-3 carrying its invoice data as an embedded XML file."""
