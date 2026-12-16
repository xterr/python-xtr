"""How a PDF reader opens a converted document."""

from __future__ import annotations

from abc import ABC
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import InitialView, Magnification, PageLayout
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

__all__ = ["ViewerPreferencesBehavior"]

_ALL_BOOKMARK_LEVELS: Final = -1
_MOST_BOOKMARK_LEVELS: Final = 10


class ViewerPreferencesBehavior(BuilderInterface, ABC):
    """How a PDF reader opens the document: its side panel, page, zoom, layout and window.

    LibreOffice writes them into the PDF as it exports it; a reader is free to ignore them.
    """

    @configuration_node
    def initial_view(self, view: InitialView) -> Self:
        """Say which side panel a reader opens beside the document.

        Args:
            view: The panel; Gotenberg's own is the reader's default.

        Returns:
            This builder.
        """
        self.get_body_bag().set("initialView", view)
        return self

    @configuration_node
    def initial_page(self, page: int) -> Self:
        """Say which page a reader opens the document at.

        Args:
            page: The page's number, from 1; Gotenberg's own is 1.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``page`` is below 1, which Gotenberg
                refuses.
        """
        if page < 1:
            raise InvalidBuilderConfigurationError(
                f"The page a reader opens at is numbered 1 or more, got {page}"
            )
        self.get_body_bag().set("initialPage", page)
        return self

    @configuration_node
    def magnification(self, magnification: Magnification) -> Self:
        """Say how a reader fits the page to its window.

        Args:
            magnification: How; :attr:`Magnification.ZOOM` applies :meth:`zoom`.

        Returns:
            This builder.
        """
        self.get_body_bag().set("magnification", magnification)
        return self

    @configuration_node
    def zoom(self, zoom: int) -> Self:
        """Give the zoom a reader opens the document at, with ``magnification(ZOOM)`` only.

        Args:
            zoom: The zoom, in percent; Gotenberg's own is 100.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``zoom`` is below 1, which Gotenberg
                refuses.
        """
        if zoom < 1:
            raise InvalidBuilderConfigurationError(f"A zoom is 1 or more percent, got {zoom}")
        self.get_body_bag().set("zoom", zoom)
        return self

    @configuration_node
    def page_layout(self, layout: PageLayout) -> Self:
        """Say how a reader lays the pages out.

        Args:
            layout: The layout; Gotenberg's own is the reader's default.

        Returns:
            This builder.
        """
        self.get_body_bag().set("pageLayout", layout)
        return self

    @configuration_node
    def open_bookmark_levels(self, levels: int) -> Self:
        """Say how many levels of bookmarks a reader opens unfolded.

        Args:
            levels: From 1 to 10, or -1 for every level; Gotenberg's own is -1.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``levels`` is anything else, which
                Gotenberg refuses.
        """
        if levels != _ALL_BOOKMARK_LEVELS and not 1 <= levels <= _MOST_BOOKMARK_LEVELS:
            raise InvalidBuilderConfigurationError(
                f"The levels of bookmarks a reader unfolds are -1, or from 1 to 10, got {levels}"
            )
        self.get_body_bag().set("openBookmarkLevels", levels)
        return self

    @configuration_node
    def resize_window_to_initial_page(self, resize: bool = True) -> Self:
        """Have a reader size its window to the first page it shows.

        Args:
            resize: Whether it does; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("resizeWindowToInitialPage", resize)
        return self

    @configuration_node
    def center_window(self, center: bool = True) -> Self:
        """Have a reader center its window on the screen.

        Args:
            center: Whether it does; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("centerWindow", center)
        return self

    @configuration_node
    def open_in_full_screen_mode(self, full_screen: bool = True) -> Self:
        """Have a reader open the document full screen.

        Args:
            full_screen: Whether it does; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("openInFullScreenMode", full_screen)
        return self

    @configuration_node
    def display_pdf_document_title(self, display: bool = True) -> Self:
        """Have a reader title its window with the document's title, rather than file name.

        Args:
            display: Whether it does; Gotenberg's own is ``True``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("displayPDFDocumentTitle", display)
        return self

    @configuration_node
    def hide_viewer_menubar(self, hide: bool = True) -> Self:
        """Have a reader hide its menu bar.

        Args:
            hide: Whether it does; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("hideViewerMenubar", hide)
        return self

    @configuration_node
    def hide_viewer_toolbar(self, hide: bool = True) -> Self:
        """Have a reader hide its toolbar.

        Args:
            hide: Whether it does; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("hideViewerToolbar", hide)
        return self

    @configuration_node
    def hide_viewer_window_controls(self, hide: bool = True) -> Self:
        """Have a reader hide the controls of its window.

        Args:
            hide: Whether it does; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("hideViewerWindowControls", hide)
        return self
