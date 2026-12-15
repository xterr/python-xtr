"""The text LibreOffice draws over every page as it exports a document."""

from __future__ import annotations

import math
import re
from abc import ABC
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

__all__ = ["NativeWatermarkBehavior"]

_TEXT: Final = "nativeWatermarkText"
_TILED_TEXT: Final = "nativeTiledWatermarkText"
_COLOR: Final = re.compile(r"#[0-9A-Fa-f]{6}")


class NativeWatermarkBehavior(BuilderInterface, ABC):
    """A watermark LibreOffice draws on every page: one text across it, or a grid of them.

    LibreOffice draws one of the two only, so Gotenberg refuses a request asking for both: a
    builder mixing this in checks it by calling :meth:`_check_single_watermark` from its
    ``_validate()``. Its color, font, size and rotation apply to the text across the page
    only. The stamp-text stage draws a text on a PDF, after the conversion.
    """

    @configuration_node
    def native_watermark_text(self, text: str) -> Self:
        """Draw a text across every page.

        Args:
            text: The text. An empty one draws none, which leaves the tiled watermark free.

        Returns:
            This builder.
        """
        if text:
            self.get_body_bag().set(_TEXT, text)
        else:
            self.get_body_bag().unset(_TEXT)
        return self

    @configuration_node
    def native_watermark_color(self, color: str) -> Self:
        """Give the color of the text drawn across every page.

        Args:
            color: The color, as ``#rrggbb``; Gotenberg's own is ``#7ffe7f``.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``color`` is not ``#rrggbb``, which
                Gotenberg refuses.
        """
        if _COLOR.fullmatch(color) is None:
            raise InvalidBuilderConfigurationError(
                f"The color of a watermark is written #rrggbb, such as '#7ffe7f'; {color!r} given"
            )
        self.get_body_bag().set("nativeWatermarkColor", color)
        return self

    @configuration_node
    def native_watermark_font_size(self, size: int) -> Self:
        """Give the size of the text drawn across every page, rather than spanning the page.

        Args:
            size: The size, in points.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``size`` is below 0, which Gotenberg
                refuses.
        """
        if size < 0:
            raise InvalidBuilderConfigurationError(
                f"The font size of a watermark is 0 or more points, got {size}"
            )
        self.get_body_bag().set("nativeWatermarkFontSize", size)
        return self

    @configuration_node
    def native_watermark_rotation(self, degrees: float) -> Self:
        """Turn the text drawn across every page.

        Without it, the text runs down a portrait page, and across a landscape one.

        Args:
            degrees: The angle, counter-clockwise: 0 writes the text across the page.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``degrees`` is no finite number, which
                Gotenberg refuses.
        """
        if not math.isfinite(degrees):
            raise InvalidBuilderConfigurationError(
                f"The rotation of a watermark is an angle in degrees, got {degrees}"
            )
        self.get_body_bag().set("nativeWatermarkRotation", degrees)
        return self

    @configuration_node
    def native_watermark_font(self, font: str) -> Self:
        """Give the font of the text drawn across every page.

        Args:
            font: The font's name, such as ``"Liberation Sans"``; Gotenberg's own is
                ``Helvetica``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("nativeWatermarkFont", font)
        return self

    @configuration_node
    def native_tiled_watermark_text(self, text: str) -> Self:
        """Repeat a text across every page, in a grid.

        Args:
            text: The text. An empty one draws none, which leaves the watermark across the
                page free.

        Returns:
            This builder.
        """
        if text:
            self.get_body_bag().set(_TILED_TEXT, text)
        else:
            self.get_body_bag().unset(_TILED_TEXT)
        return self

    def _check_single_watermark(self) -> None:
        """Refuse a watermark across the page and a tiled one together.

        Raises:
            InvalidBuilderConfigurationError: When both are asked for: LibreOffice would draw
                one only, and Gotenberg answers with a 400.
        """
        bag = self.get_body_bag()
        if bag.get(_TEXT) is not None and bag.get(_TILED_TEXT) is not None:
            raise InvalidBuilderConfigurationError(
                "LibreOffice draws one watermark: a text across the page or a tiled one, not "
                "both. Give the one to leave out an empty text"
            )
