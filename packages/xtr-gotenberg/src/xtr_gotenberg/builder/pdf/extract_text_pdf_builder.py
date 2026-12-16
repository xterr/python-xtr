"""The builder writing out the text of each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import ExtractTextFormat
from xtr_gotenberg.stage import ExtractTextStage

from ._stage_options import StageOptionsBuilder

__all__ = ["ExtractTextPdfBuilder"]


@final
class ExtractTextPdfBuilder(StageOptionsBuilder, stage=ExtractTextStage):
    """Writes out the text each PDF shows.

    Sends to ``forms/pdf/extract-text``, the options of
    :class:`~xtr_gotenberg.stage.ExtractTextStage`. One PDF's text comes back as a plain text
    or a Markdown file; several, as a ZIP archive of them. The result's content type and file
    name say which.
    """

    def pages(self, pages: str) -> Self:
        """Say which pages to read; every page by default.

        Args:
            pages: Such as ``"1-2"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("pages", pages)

    @configuration_node
    def format(self, text_format: ExtractTextFormat) -> Self:
        """Choose the format of the text; plain text by default.

        Args:
            text_format: :attr:`ExtractTextFormat.TEXT`, or :attr:`ExtractTextFormat.MARKDOWN`
                for the headings, lists, tables and links the PDF's structure gives.

        Returns:
            This builder.
        """
        return self._set_stage_option("format", text_format)

    @configuration_node
    def invisible(self, include: bool = True) -> Self:
        """Add the text a searchable scan carries under its image.

        Args:
            include: Whether that text is added.

        Returns:
            This builder.
        """
        return self._set_stage_option("invisible", include)

    @configuration_node
    def artifacts(self, include: bool = True) -> Self:
        """Add the headers, footers and page numbers.

        Args:
            include: Whether they are added.

        Returns:
            This builder.
        """
        return self._set_stage_option("artifacts", include)

    @configuration_node
    def annotations(self, include: bool = True) -> Self:
        """Add the text annotations show.

        Args:
            include: Whether it is added.

        Returns:
            This builder.
        """
        return self._set_stage_option("annotations", include)
