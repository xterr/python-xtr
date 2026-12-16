"""The builders of every Gotenberg route taking a screenshot."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_gotenberg.builder.screenshot import (
        HtmlScreenshotBuilder,
        MarkdownScreenshotBuilder,
        UrlScreenshotBuilder,
    )

__all__ = ["GotenbergScreenshotInterface"]


@runtime_checkable
class GotenbergScreenshotInterface(Protocol):
    """Makes the builder of each Gotenberg route taking a screenshot through Chromium.

    Each call hands back a new builder, holding the defaults the application configured for
    its class and nothing else: a builder is made for one image, and never shared.
    """

    def html(self) -> HtmlScreenshotBuilder:
        """Return a new builder taking a screenshot of an HTML page."""
        ...

    def url(self) -> UrlScreenshotBuilder:
        """Return a new builder taking a screenshot of the page at a URL."""
        ...

    def markdown(self) -> MarkdownScreenshotBuilder:
        """Return a new builder taking a screenshot of Markdown files, laid out in a page."""
        ...
