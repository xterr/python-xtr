"""The builder stamping a line of text over the pages of each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import StampPosition, StandardFont
from xtr_gotenberg.stage import StampTextStage

from ._stage_options import StageOptionsBuilder

__all__ = ["StampTextPdfBuilder"]


@final
class StampTextPdfBuilder(StageOptionsBuilder, stage=StampTextStage):
    """Stamps a line of text — ``DRAFT``, a reference — over pages of each PDF.

    Sends to ``forms/pdf/stamp-text``, the options of
    :class:`~xtr_gotenberg.stage.StampTextStage`. How the text looks and where it goes are
    configuration nodes, so an application can give every stamp its house style; the text
    and the pages are the document's own. Coordinates are in points from the bottom-left
    corner of the page, or offsets from :meth:`position` when it is given.
    """

    def text(self, text: str) -> Self:
        """Give the text to stamp.

        Args:
            text: The line of text, which cannot be empty.

        Returns:
            This builder.
        """
        return self._set_stage_option("text", text)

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
        """Place the text across the page.

        Args:
            x: In points from the left edge, or an offset from :meth:`position`.

        Returns:
            This builder.
        """
        return self._set_stage_option("x", x)

    @configuration_node
    def y(self, y: float) -> Self:
        """Place the text up the page.

        Args:
            y: In points from the bottom edge, or an offset from :meth:`position`.

        Returns:
            This builder.
        """
        return self._set_stage_option("y", y)

    @configuration_node
    def position(self, position: StampPosition) -> Self:
        """Place the text against the page, with :meth:`x` and :meth:`y` as offsets.

        Args:
            position: Such as :attr:`StampPosition.CENTER`.

        Returns:
            This builder.
        """
        return self._set_stage_option("position", position)

    @configuration_node
    def font_size(self, size: float) -> Self:
        """Size the text; 12 points by default.

        Args:
            size: In points, greater than 0.

        Returns:
            This builder.
        """
        return self._set_stage_option("font_size", size)

    @configuration_node
    def font(self, font: StandardFont) -> Self:
        """Write the text in one of the standard fonts; Helvetica by default.

        Args:
            font: Such as :attr:`StandardFont.COURIER`.

        Returns:
            This builder.
        """
        return self._set_stage_option("font", font)

    @configuration_node
    def color(self, color: str) -> Self:
        """Color the text; black by default.

        Args:
            color: A hexadecimal ``#rrggbb`` color, such as ``"#ff0000"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("color", color)

    @configuration_node
    def opacity(self, opacity: float) -> Self:
        """Let the page show through the text; opaque by default.

        Args:
            opacity: From 0, invisible, to 1, opaque.

        Returns:
            This builder.
        """
        return self._set_stage_option("opacity", opacity)

    @configuration_node
    def rotation(self, degrees: float) -> Self:
        """Turn the text.

        Args:
            degrees: Counter-clockwise.

        Returns:
            This builder.
        """
        return self._set_stage_option("rotation", degrees)
