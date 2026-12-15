"""The header and the footer Chromium prints on each page of a PDF."""

from __future__ import annotations

from abc import ABC
from collections.abc import Mapping
from typing import TYPE_CHECKING, Final, Self

from xtr_gotenberg.decorator import configuration_node

from ._part_behavior import PartBehavior

if TYPE_CHECKING:
    import os

__all__ = ["HeaderFooterBehavior"]

_HEADER: Final = "header.html"
_FOOTER: Final = "footer.html"


class HeaderFooterBehavior(PartBehavior, ABC):
    """The header and the footer of a PDF, sent under ``files``.

    They go as ``header.html`` and ``footer.html``. Chromium prints each in the page's top or
    bottom margin, and fills an element of class ``date``, ``title``, ``url``, ``pageNumber``
    or ``totalPages`` with that value. Each is given, like the page, from a template, as HTML
    or as a file, the latest replacing the one before; an empty template or HTML sends none,
    dropping a configured default. Only the routes printing a PDF read them: a screenshot has
    no pages.
    """

    @configuration_node
    def header(self, template: str, context: Mapping[str, object] | None = None) -> Self:
        """Give the header as a template, rendered when the document is asked for.

        Args:
            template: The template's name, as the template renderer finds it. Empty, no
                header is sent.
            context: The variables the template reads, copied now.

        Returns:
            This builder.

        Raises:
            GotenbergRuntimeError: When the builder has no template renderer: xtr-jinja is not
                installed.
            InvalidBuilderConfigurationError: When ``context`` uses the name the builder is
                given under.
        """
        self._set_template(_HEADER, template, context)
        return self

    def header_raw(self, html: str) -> Self:
        """Give the header as HTML; empty, no header is sent.

        Returns:
            This builder.
        """
        self._set_html(_HEADER, html)
        return self

    def header_file(self, path: str | os.PathLike[str]) -> Self:
        """Give the header as an HTML file, found now, read only as the request goes out.

        Finding it looks at the file system on the calling thread: from a coroutine, call
        this through :func:`asyncio.to_thread`.

        Args:
            path: The file: absolute, or relative to the asset directories.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``path`` is a URL, or no file is found where
                it says.
        """
        self._set_html_file(_HEADER, path)
        return self

    @configuration_node
    def footer(self, template: str, context: Mapping[str, object] | None = None) -> Self:
        """Give the footer as a template, rendered when the document is asked for.

        Args:
            template: The template's name, as the template renderer finds it. Empty, no
                footer is sent.
            context: The variables the template reads, copied now.

        Returns:
            This builder.

        Raises:
            GotenbergRuntimeError: When the builder has no template renderer: xtr-jinja is not
                installed.
            InvalidBuilderConfigurationError: When ``context`` uses the name the builder is
                given under.
        """
        self._set_template(_FOOTER, template, context)
        return self

    def footer_raw(self, html: str) -> Self:
        """Give the footer as HTML; empty, no footer is sent.

        Returns:
            This builder.
        """
        self._set_html(_FOOTER, html)
        return self

    def footer_file(self, path: str | os.PathLike[str]) -> Self:
        """Give the footer as an HTML file, found now, read only as the request goes out.

        Finding it looks at the file system on the calling thread: from a coroutine, call
        this through :func:`asyncio.to_thread`.

        Args:
            path: The file: absolute, or relative to the asset directories.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``path`` is a URL, or no file is found where
                it says.
        """
        self._set_html_file(_FOOTER, path)
        return self
