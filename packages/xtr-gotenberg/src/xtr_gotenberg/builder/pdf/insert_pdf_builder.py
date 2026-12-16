"""The builder inserting the pages of another PDF into each PDF."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, final

from xtr_gotenberg.builder.behavior._upload import upload
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import InsertStage

from ._stage_options import StageOptionsBuilder

if TYPE_CHECKING:
    from xtr_gotenberg.builder.behavior._upload import FileSource

__all__ = ["InsertPdfBuilder"]


@final
class InsertPdfBuilder(StageOptionsBuilder, stage=InsertStage):
    """Inserts the pages of another PDF — a cover, an annex — into each PDF.

    Sends to ``forms/pdf/insert``, the options of :class:`~xtr_gotenberg.stage.InsertStage`.
    The PDF given to :meth:`source` is uploaded with the others, and only read from.
    """

    def source(self, source: FileSource) -> Self:
        """Give the PDF whose pages are inserted.

        It is named, uploaded and found by Gotenberg under its last segment, its control
        characters dropped, composed to NFC; the PDFs to work on are sorted around it.

        Args:
            source: A path, a :class:`~xtr_http_client_contracts.MultipartFile`, or a name
                with its bytes.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When it is none of these kinds, a path names no
                file, or the PDF has no name left once sanitized.
        """
        return self._set_stage_option("source", upload(source))

    def at(self, page: int) -> Self:
        """Say which page the insertion follows.

        Args:
            page: A page number; 0, the default, inserts before the first page.

        Returns:
            This builder.
        """
        return self._set_stage_option("at", page)

    def source_pages(self, pages: str) -> Self:
        """Say which pages of the source to insert; every one by default.

        Args:
            pages: Such as ``"1-2"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("source_pages", pages)

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be extended: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)
