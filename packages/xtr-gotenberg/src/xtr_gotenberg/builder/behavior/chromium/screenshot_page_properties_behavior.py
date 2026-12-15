"""How Chromium takes a screenshot: the window, the part captured, and the image written."""

from __future__ import annotations

import math
from abc import ABC
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import ScreenshotFormat
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

__all__ = ["ScreenshotPagePropertiesBehavior"]

_SELECTOR: Final = "selector"
_LOWEST_QUALITY: Final = 1
_HIGHEST_QUALITY: Final = 100


class ScreenshotPagePropertiesBehavior(BuilderInterface, ABC):
    """The window a page is captured in, what of it is captured, and the image it gives.

    Chromium lays the page out in a window ``width`` by ``height`` pixels wide, and captures
    the whole page unless told to keep to the window (:meth:`clip`) or to one element
    (:meth:`selector`). Each option is sent under the field Gotenberg reads it from; an
    option left unset leaves Gotenberg's own: an 800 by 600 window, the whole page, a PNG.
    """

    @configuration_node
    def width(self, width: int) -> Self:
        """Give the width of the window the page is laid out in.

        Args:
            width: In CSS pixels; Gotenberg's own is 800.

        Returns:
            This builder.
        """
        self.get_body_bag().set("width", width)
        return self

    @configuration_node
    def height(self, height: int) -> Self:
        """Give the height of the window the page is laid out in.

        Args:
            height: In CSS pixels; Gotenberg's own is 600.

        Returns:
            This builder.
        """
        self.get_body_bag().set("height", height)
        return self

    @configuration_node
    def clip(self, clip: bool = True) -> Self:
        """Say whether to capture the window alone, rather than the whole page.

        Args:
            clip: Whether the image is cut to the window's width and height; Gotenberg's own
                is ``False``. :meth:`selector` takes precedence.

        Returns:
            This builder.
        """
        self.get_body_bag().set("clip", clip)
        return self

    @configuration_node
    def selector(self, selector: str) -> Self:
        """Give the element to capture alone, cutting the image to its box.

        Args:
            selector: A CSS selector, such as ``#chart``: the first element it matches is
                captured. Gotenberg answers 400 when it matches none with a visible box.
                Empty, the whole page is captured.

        Returns:
            This builder.
        """
        if selector:
            self.get_body_bag().set(_SELECTOR, selector)
        else:
            self.get_body_bag().unset(_SELECTOR)
        return self

    @configuration_node
    def format(self, image_format: ScreenshotFormat) -> Self:
        """Give the format of the image.

        Args:
            image_format: PNG, JPEG or WebP; Gotenberg's own is PNG. The image comes back
                with its content type.

        Returns:
            This builder.
        """
        self.get_body_bag().set("format", image_format)
        return self

    @configuration_node
    def quality(self, quality: int) -> Self:
        """Give the compression quality of a JPEG image; higher is sharper and heavier.

        Args:
            quality: From 1 to 100; Gotenberg's own is 100. A PNG or WebP image does not
                read it.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``quality`` is outside 1 to 100, which
                Gotenberg refuses whatever the format.
        """
        if not _LOWEST_QUALITY <= quality <= _HIGHEST_QUALITY:
            raise InvalidBuilderConfigurationError(
                f"The quality of a screenshot goes from 1 to 100, got {quality}"
            )
        self.get_body_bag().set("quality", quality)
        return self

    @configuration_node
    def omit_background(self, omit: bool = True) -> Self:
        """Say whether to leave out the white background a page has by default.

        Args:
            omit: Whether a page setting no background of its own is captured transparent,
                which PNG and WebP keep; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("omitBackground", omit)
        return self

    @configuration_node
    def optimize_for_speed(self, optimize: bool = True) -> Self:
        """Say whether to encode the image fast, rather than small.

        Args:
            optimize: Whether it is; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("optimizeForSpeed", optimize)
        return self

    @configuration_node
    def device_scale_factor(self, factor: float) -> Self:
        """Give how many image pixels each CSS pixel takes: 2 for a sharp, retina image.

        The image grows with it: a window 800 pixels wide at 2 gives an image 1600 wide.

        Args:
            factor: The ratio; Gotenberg's own is 1.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``factor`` is no finite number, which
                Gotenberg refuses.
        """
        if not math.isfinite(factor):
            raise InvalidBuilderConfigurationError(
                f"The scale factor of a screenshot is a number, got {factor}"
            )
        self.get_body_bag().set("deviceScaleFactor", factor)
        return self
