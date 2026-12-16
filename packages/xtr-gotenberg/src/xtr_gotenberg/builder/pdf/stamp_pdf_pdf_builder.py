"""The builder stamping a page of another PDF over the pages of each PDF."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, final

from xtr_gotenberg.builder.behavior._upload import upload
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import StampPosition
from xtr_gotenberg.stage import StampPdfStage

from ._stage_options import StageOptionsBuilder

if TYPE_CHECKING:
    from xtr_gotenberg.builder.behavior._upload import FileSource

__all__ = ["StampPdfPdfBuilder"]


@final
class StampPdfPdfBuilder(StageOptionsBuilder, stage=StampPdfStage):
    """Stamps a page of another PDF — a letterhead, a vector logo — over pages of each PDF.

    Sends to ``forms/pdf/stamp-pdf``, the options of
    :class:`~xtr_gotenberg.stage.StampPdfStage`. The PDF given to :meth:`source` is uploaded
    with the others, and only read from. How big and where the stamp goes are configuration
    nodes; the source, its page and the pages stamped are the document's own. Coordinates
    are in points from the bottom-left corner of the page, or offsets from :meth:`position`
    when it is given.
    """

    def source(self, source: FileSource) -> Self:
        """Give the PDF holding the stamp.

        It is named, uploaded and found by Gotenberg under its last segment, its control
        characters dropped, composed to NFC; the PDFs to stamp are sorted around it.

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

    def source_page(self, page: int) -> Self:
        """Say which page of the source to stamp; the first by default.

        Args:
            page: A page number, counted from 1.

        Returns:
            This builder.
        """
        return self._set_stage_option("source_page", page)

    def pages(self, pages: str) -> Self:
        """Say which pages to stamp; every page by default.

        Args:
            pages: Such as ``"1"`` or ``"1-3"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("pages", pages)

    @configuration_node
    def x(self, x: float) -> Self:
        """Place the stamp across the page.

        Args:
            x: In points from the left edge, or an offset from :meth:`position`.

        Returns:
            This builder.
        """
        return self._set_stage_option("x", x)

    @configuration_node
    def y(self, y: float) -> Self:
        """Place the stamp up the page.

        Args:
            y: In points from the bottom edge, or an offset from :meth:`position`.

        Returns:
            This builder.
        """
        return self._set_stage_option("y", y)

    @configuration_node
    def position(self, position: StampPosition) -> Self:
        """Place the stamp against the page, with :meth:`x` and :meth:`y` as offsets.

        Args:
            position: Such as :attr:`StampPosition.TOP`.

        Returns:
            This builder.
        """
        return self._set_stage_option("position", position)

    @configuration_node
    def scale(self, scale: float) -> Self:
        """Size the stamp against its own page; 1 by default.

        Args:
            scale: Greater than 0, such as ``0.5`` for half its size.

        Returns:
            This builder.
        """
        return self._set_stage_option("scale", scale)

    @configuration_node
    def opacity(self, opacity: float) -> Self:
        """Let the page show through the stamp; opaque by default.

        Args:
            opacity: From 0, invisible, to 1, opaque.

        Returns:
            This builder.
        """
        return self._set_stage_option("opacity", opacity)

    @configuration_node
    def rotation(self, degrees: float) -> Self:
        """Turn the stamp.

        Args:
            degrees: Counter-clockwise.

        Returns:
            This builder.
        """
        return self._set_stage_option("rotation", degrees)
