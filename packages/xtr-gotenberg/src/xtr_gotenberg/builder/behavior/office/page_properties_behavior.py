"""How LibreOffice opens a document, and the pages it exports it to."""

from __future__ import annotations

import re
from abc import ABC
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import PaperSize, Unit
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError

__all__ = ["PagePropertiesBehavior"]

_PAPER_SIZE: Final = "paperSize"
_PAPER_WIDTH: Final = "paperWidth"
_PAPER_HEIGHT: Final = "paperHeight"

# A language, then a script and a region at most: Gotenberg passes the tag on among
# LibreOffice's load options, and refuses any other so nothing more slips in with it.
_LANGUAGE_TAG: Final = re.compile(r"[A-Za-z]{2,3}(?:-[A-Za-z]{4})?(?:-(?:[A-Za-z]{2}|[0-9]{3}))?")


class PagePropertiesBehavior(BuilderInterface, ABC):
    """How LibreOffice opens a document — its password, its locale — and the pages it exports.

    Without a paper size, each document keeps its own. :meth:`paper_size` names a standard
    one, whose sides :meth:`paper_width` and :meth:`paper_height` then override one at a
    time; without it, Gotenberg takes the two sides together only, which a builder mixing
    this in checks by calling :meth:`_check_paper_sides` from its ``_validate()``.
    """

    @configuration_node
    def password(self, password: str) -> Self:
        """Give the password a protected document opens with.

        Args:
            password: The password, sent along with the document.

        Returns:
            This builder.
        """
        self.get_body_bag().set("password", password)
        return self

    @configuration_node
    def locale(self, locale: str) -> Self:
        """Write the dates, numbers and currencies that follow the reader's locale in this one.

        A spreadsheet's short dates are such. Content carrying a language of its own keeps
        it. The locale also gives its page size to a document setting none.

        Args:
            locale: A language tag, with a script and a region at most: ``"fr"``,
                ``"en-AU"``, ``"es-419"``, ``"zh-Hans-CN"``.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``locale`` is no such tag: Gotenberg
                would refuse it.
        """
        if _LANGUAGE_TAG.fullmatch(locale) is None:
            raise InvalidBuilderConfigurationError(
                "A locale is a language tag such as 'en-AU' or 'zh-Hans-CN': a language, with "
                f"a script and a region at most; {locale!r} given"
            )
        self.get_body_bag().set("locale", locale)
        return self

    @configuration_node
    def landscape(self, landscape: bool = True) -> Self:
        """Turn the pages sideways.

        Args:
            landscape: Whether they are; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("landscape", landscape)
        return self

    @configuration_node
    def paper_size(self, size: PaperSize) -> Self:
        """Export every page on a standard paper size, in place of the document's own.

        Args:
            size: The size, sent by its name.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_PAPER_SIZE, size)
        return self

    @configuration_node
    def paper_width(self, width: str | float) -> Self:
        """Give the width of the paper, overriding that of :meth:`paper_size`.

        Without a paper size, give the height too.

        Args:
            width: A length: a number of inches, or a number followed by its unit —
                ``"210mm"``, ``"21cm"``, ``"8.5in"``, ``"595pt"``.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``width`` is not such a length.
        """
        number, unit = Unit.parse(width)
        self.get_body_bag().set(_PAPER_WIDTH, f"{number:g}{unit}")
        return self

    @configuration_node
    def paper_height(self, height: str | float) -> Self:
        """Give the height of the paper, overriding that of :meth:`paper_size`.

        Without a paper size, give the width too.

        Args:
            height: A length: a number of inches, or a number followed by its unit —
                ``"297mm"``, ``"29.7cm"``, ``"11in"``, ``"842pt"``.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``height`` is not such a length.
        """
        number, unit = Unit.parse(height)
        self.get_body_bag().set(_PAPER_HEIGHT, f"{number:g}{unit}")
        return self

    @configuration_node
    def native_pages(self, pages: str) -> Self:
        """Export only some pages of each document.

        The select stage picks pages once the document is converted, and takes ``odd``,
        ``even`` and ``last`` too.

        Args:
            pages: The pages, as LibreOffice writes them: ``"1-4"``, ``"2"``, ``"1,3,5-7"``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("nativePages", pages)
        return self

    @configuration_node
    def single_page(self, single_page: bool = True) -> Self:
        """Put each sheet of a spreadsheet on one page, whatever its paper and print ranges.

        Hidden sheets are exported too.

        Args:
            single_page: Whether each sheet is; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("singlePage", single_page)
        return self

    @configuration_node
    def skip_empty_pages(self, skip: bool = True) -> Self:
        """Drop the blank pages a text document inserts on its own.

        Args:
            skip: Whether they are dropped; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("skipEmptyPages", skip)
        return self

    @configuration_node
    def update_indexes(self, update: bool = True) -> Self:
        """Update the tables of contents and the other indexes before the export.

        Args:
            update: Whether they are updated; Gotenberg's own is ``True``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("updateIndexes", update)
        return self

    @configuration_node
    def show_tracked_changes(self, show: bool = True) -> Self:
        """Show the tracked changes marked up, rather than as if every change were accepted.

        Args:
            show: Whether they are shown; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("showTrackedChanges", show)
        return self

    @configuration_node
    def fail_on_missing_fonts(self, fail: bool = True) -> Self:
        """Have Gotenberg refuse a document using fonts the server lacks.

        Gotenberg answers such a document with a 409, rather than convert it with other
        fonts. A font with a replacement of the same metrics does not count as missing.

        Args:
            fail: Whether the document is refused; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("failOnMissingFonts", fail)
        return self

    def _check_paper_sides(self) -> None:
        """Refuse one side of the paper given without the other, or a size to take it from.

        Raises:
            MissingRequiredFieldError: Naming the side missing, which Gotenberg would answer
                with a 400.
        """
        bag = self.get_body_bag()
        if bag.get(_PAPER_SIZE) is not None:
            return
        width, height = bag.get(_PAPER_WIDTH), bag.get(_PAPER_HEIGHT)
        if (width is None) == (height is None):
            return
        given, missing = ("width", "height") if height is None else ("height", "width")
        raise MissingRequiredFieldError(
            f"A paper {given} is given with no {missing}, and no paper size to take it from: "
            f"Gotenberg takes both sides together, or a paper_size() whose {missing} is kept"
        )
