"""Makes the builder of each Gotenberg route taking a screenshot."""

from __future__ import annotations

from typing import final, override

from xtr_gotenberg.builder.screenshot import (
    HtmlScreenshotBuilder,
    MarkdownScreenshotBuilder,
    UrlScreenshotBuilder,
)

from ._builder_facade import BuilderFacade
from .gotenberg_screenshot_interface import GotenbergScreenshotInterface

__all__ = ["GotenbergScreenshot"]


@final
class GotenbergScreenshot(BuilderFacade, GotenbergScreenshotInterface):
    """Makes a new builder per call for each route taking a screenshot.

    It holds only what every builder is made from, and the defaults the application
    configured, set on each builder before it is handed out. Each method is documented on
    :class:`GotenbergScreenshotInterface`.
    """

    __slots__ = ()

    @override
    def html(self) -> HtmlScreenshotBuilder:
        return self._content_builder(HtmlScreenshotBuilder)

    @override
    def url(self) -> UrlScreenshotBuilder:
        return self._webhook_builder(UrlScreenshotBuilder)

    @override
    def markdown(self) -> MarkdownScreenshotBuilder:
        return self._content_builder(MarkdownScreenshotBuilder)
