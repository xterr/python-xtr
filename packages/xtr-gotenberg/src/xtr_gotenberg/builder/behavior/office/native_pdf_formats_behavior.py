"""The archival and accessible PDF formats LibreOffice exports a document in."""

from __future__ import annotations

from abc import ABC
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import NativePdfa, NativePdfua
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

__all__ = ["NativePdfFormatsBehavior"]

_PDFA: Final = "nativePdfa"
_PDFUA: Final = "nativePdfua"


class NativePdfFormatsBehavior(BuilderInterface, ABC):
    """The PDF/A and PDF/UA formats LibreOffice exports a document in, as it converts it.

    The remediate stage reaches the other levels, from any PDF. LibreOffice cannot export
    PDF/A-4 with PDF/UA, so Gotenberg refuses the pair: a builder mixing this in checks it by
    calling :meth:`_check_native_pdf_formats` from its ``_validate()``.
    """

    @configuration_node
    def native_pdfa(self, pdfa: NativePdfa) -> Self:
        """Export each document as PDF/A, for archiving.

        Args:
            pdfa: The PDF/A level.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_PDFA, pdfa)
        return self

    @configuration_node
    def native_pdfua(self, pdfua: NativePdfua = NativePdfua.PDF_UA_1) -> Self:
        """Export each document as PDF/UA, an accessible PDF.

        With :meth:`native_pdfa`, the document needs a title.

        Args:
            pdfua: The PDF/UA level: PDF/UA-1, the one LibreOffice exports.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_PDFUA, pdfua)
        return self

    @configuration_node
    def native_tagged_pdf(self, tagged: bool = True) -> Self:
        """Export a tagged PDF, whose structure screen readers follow, without claiming PDF/UA.

        Gotenberg tags it whatever this says when a stage extracts its text as Markdown,
        which reads that structure.

        Args:
            tagged: Whether it is tagged; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("nativeTaggedPdf", tagged)
        return self

    def _check_native_pdf_formats(self) -> None:
        """Refuse PDF/A-4 with PDF/UA, which LibreOffice claims without meeting.

        Raises:
            InvalidBuilderConfigurationError: When both are asked for, which Gotenberg answers
                with a 400.
        """
        bag = self.get_body_bag()
        if bag.get(_PDFA) == NativePdfa.PDF_A_4 and bag.get(_PDFUA) is not None:
            raise InvalidBuilderConfigurationError(
                "LibreOffice exports PDF/A-4 with PDF/UA as a PDF/UA-2 file failing PDF/UA-2: "
                "ask for neither here, and add RemediateStage((RemediationProfile.PDF_A_4, "
                "RemediationProfile.PDF_UA_2)) to the stages instead"
            )
