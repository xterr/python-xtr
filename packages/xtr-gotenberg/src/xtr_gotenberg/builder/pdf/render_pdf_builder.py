"""The builder drawing the pages of each PDF as images."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import RenderFormat
from xtr_gotenberg.stage import RenderStage

from ._stage_options import StageOptionsBuilder

__all__ = ["RenderPdfBuilder"]


@final
class RenderPdfBuilder(StageOptionsBuilder, stage=RenderStage):
    """Draws pages of each PDF as images.

    Sends to ``forms/pdf/render``, the options of :class:`~xtr_gotenberg.stage.RenderStage`.
    One page of one PDF comes back as the image itself, a PNG or a JPEG; anything more, as a
    ZIP archive of the images. The result's content type and file name say which.

    A quality applies to JPEG alone: one given while the format is PNG, or left at PNG, is
    refused before anything is sent.
    """

    def pages(self, pages: str) -> Self:
        """Say which pages to draw; every page by default.

        Args:
            pages: Such as ``"1"`` or ``"1-3"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("pages", pages)

    @configuration_node
    def dpi(self, dpi: int) -> Self:
        """Set the resolution of the images; 150 by default.

        Args:
            dpi: Dots per inch, 1 or more.

        Returns:
            This builder.
        """
        return self._set_stage_option("dpi", dpi)

    @configuration_node
    def format(self, image_format: RenderFormat) -> Self:
        """Choose the image format; PNG by default.

        Args:
            image_format: :attr:`RenderFormat.PNG` or :attr:`RenderFormat.JPEG`.

        Returns:
            This builder.
        """
        return self._set_stage_option("format", image_format)

    @configuration_node
    def quality(self, quality: int) -> Self:
        """Set the quality of JPEG images; 100 by default.

        Args:
            quality: From 1 to 100. Only taken with :attr:`RenderFormat.JPEG`.

        Returns:
            This builder.
        """
        return self._set_stage_option("quality", quality)
