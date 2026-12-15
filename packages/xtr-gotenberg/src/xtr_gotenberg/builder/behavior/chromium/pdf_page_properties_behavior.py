"""The paper Chromium prints a page on, and what of the page it prints."""

from __future__ import annotations

from abc import ABC
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import PaperSize, Unit
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

__all__ = ["PdfPagePropertiesBehavior"]

_MARGIN_TOP: Final = "marginTop"
_MARGIN_RIGHT: Final = "marginRight"
_MARGIN_BOTTOM: Final = "marginBottom"
_MARGIN_LEFT: Final = "marginLeft"
_PRINT_BACKGROUND: Final = "printBackground"
_OMIT_BACKGROUND: Final = "omitBackground"

# Chromium's own range for the print scale, which Gotenberg answers anything outside with a 400.
_MIN_SCALE: Final = 0.1
_MAX_SCALE: Final = 2.0


class PdfPagePropertiesBehavior(BuilderInterface, ABC):
    """The paper a page is printed on — its size, its margins, its orientation — and what of it.

    Without a size, Chromium prints on Letter paper, with margins of 0.39 inches. A length is
    a number of inches, or a number followed by its unit: ``"210mm"``, ``"21cm"``,
    ``"595pt"``, ``"794px"``, ``"50pc"``. :meth:`paper_size` names a standard size, whose
    sides :meth:`paper_width` and :meth:`paper_height` then override one at a time.

    Gotenberg drops the page's white background only over a printed background, and refuses
    one without the other: a builder mixing this in calls :meth:`_check_background` from its
    ``_validate()``.
    """

    @configuration_node
    def paper_size(self, size: PaperSize) -> Self:
        """Print on a standard paper size, sent by its name.

        Returns:
            This builder.
        """
        self.get_body_bag().set("paperSize", size)
        return self

    @configuration_node
    def paper_width(self, width: str | float) -> Self:
        """Give the width of the paper, overriding that of :meth:`paper_size`.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``width`` is no length, or is negative.
        """
        return self._set_length("paperWidth", width)

    @configuration_node
    def paper_height(self, height: str | float) -> Self:
        """Give the height of the paper, overriding that of :meth:`paper_size`.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``height`` is no length, or is negative.
        """
        return self._set_length("paperHeight", height)

    @configuration_node
    def margin_top(self, margin: str | float) -> Self:
        """Give the top margin, which the header is printed in.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``margin`` is no length, or is negative.
        """
        return self._set_length(_MARGIN_TOP, margin)

    @configuration_node
    def margin_bottom(self, margin: str | float) -> Self:
        """Give the bottom margin, which the footer is printed in.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``margin`` is no length, or is negative.
        """
        return self._set_length(_MARGIN_BOTTOM, margin)

    @configuration_node
    def margin_left(self, margin: str | float) -> Self:
        """Give the left margin.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``margin`` is no length, or is negative.
        """
        return self._set_length(_MARGIN_LEFT, margin)

    @configuration_node
    def margin_right(self, margin: str | float) -> Self:
        """Give the right margin.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``margin`` is no length, or is negative.
        """
        return self._set_length(_MARGIN_RIGHT, margin)

    def margins(
        self, top: str | float, right: str | float, bottom: str | float, left: str | float
    ) -> Self:
        """Give the four margins at once, in the order a CSS ``margin`` gives them.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When a margin is no length, or is negative. No
                margin is changed then.
        """
        sides = {_MARGIN_TOP: top, _MARGIN_RIGHT: right, _MARGIN_BOTTOM: bottom, _MARGIN_LEFT: left}
        lengths = {field: _length(margin) for field, margin in sides.items()}
        for field, length in lengths.items():
            self.get_body_bag().set(field, length)
        return self

    @configuration_node
    def landscape(self, landscape: bool = True) -> Self:
        """Turn the paper sideways; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("landscape", landscape)
        return self

    @configuration_node
    def prefer_css_page_size(self, prefer: bool = True) -> Self:
        """Print on the size the page's CSS ``@page`` rule sets, over the paper size given.

        Returns:
            This builder.
        """
        self.get_body_bag().set("preferCssPageSize", prefer)
        return self

    @configuration_node
    def scale(self, scale: float) -> Self:
        """Scale the rendering of the page; Gotenberg's own is ``1``.

        Args:
            scale: From ``0.1`` to ``2``, the range Chromium takes.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``scale`` is outside that range.
        """
        if not _MIN_SCALE <= scale <= _MAX_SCALE:
            raise InvalidBuilderConfigurationError(
                f"Chromium scales a page from {_MIN_SCALE:g} to {_MAX_SCALE:g}; {scale:g} given"
            )
        self.get_body_bag().set("scale", scale)
        return self

    @configuration_node
    def print_background(self, print_background: bool = True) -> Self:
        """Print the background the page sets on ``html`` and ``body``; off by default.

        Chromium prints the backgrounds of other elements — table fills, colored boxes —
        either way.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_PRINT_BACKGROUND, print_background)
        return self

    @configuration_node
    def omit_background(self, omit: bool = True) -> Self:
        """Drop the white background a page has by default, for a transparent PDF.

        Gotenberg takes it with :meth:`print_background` only.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_OMIT_BACKGROUND, omit)
        return self

    @configuration_node
    def single_page(self, single_page: bool = True) -> Self:
        """Print the whole page on one page, as tall as its content.

        It overrides the paper height and the pages given to :meth:`native_pages`.

        Returns:
            This builder.
        """
        self.get_body_bag().set("singlePage", single_page)
        return self

    @configuration_node
    def native_pages(self, pages: str) -> Self:
        """Print only some pages.

        The select stage picks pages once the page is printed, and takes ``odd``, ``even``
        and ``last`` too.

        Args:
            pages: The pages, as Chromium writes them: ``"1-5, 8, 11-13"``. A page past the
                end is answered with a 400. Empty, every page is printed.

        Returns:
            This builder.
        """
        if pages:
            self.get_body_bag().set("nativePages", pages)
        else:
            self.get_body_bag().unset("nativePages")
        return self

    @configuration_node
    def native_bookmarks(self, native_bookmarks: bool = True) -> Self:
        """Build the PDF's bookmarks from the page's headings, tagging the PDF too.

        Returns:
            This builder.
        """
        self.get_body_bag().set("nativeBookmarks", native_bookmarks)
        return self

    @configuration_node
    def native_tagged_pdf(self, native_tagged_pdf: bool = True) -> Self:
        """Write a tagged PDF, whose structure a screen reader follows.

        Returns:
            This builder.
        """
        self.get_body_bag().set("nativeTaggedPdf", native_tagged_pdf)
        return self

    def _check_background(self) -> None:
        """Refuse the page's background dropped where it is not printed.

        Raises:
            InvalidBuilderConfigurationError: When it is, which Gotenberg answers with a 400.
        """
        bag = self.get_body_bag()
        if bag.get(_OMIT_BACKGROUND) is True and bag.get(_PRINT_BACKGROUND) is not True:
            raise InvalidBuilderConfigurationError(
                "Gotenberg drops the page's white background only over a printed background: "
                "omit_background() needs print_background() too"
            )

    def _set_length(self, field: str, length: str | float) -> Self:
        """Send ``length`` as ``field``, with its unit.

        Raises:
            InvalidBuilderConfigurationError: When ``length`` is no length, or is negative.
        """
        self.get_body_bag().set(field, _length(length))
        return self


def _length(length: str | float) -> str:
    """Return ``length`` as Gotenberg reads it: a number followed by its unit.

    Raises:
        InvalidBuilderConfigurationError: When ``length`` is no length, or is negative, which
            Gotenberg answers with a 400.
    """
    number, unit = Unit.parse(length)
    if number < 0:
        raise InvalidBuilderConfigurationError(
            f"'{length}' is a negative length, where Gotenberg takes a length of 0 or more"
        )
    return f"{number:g}{unit}"
