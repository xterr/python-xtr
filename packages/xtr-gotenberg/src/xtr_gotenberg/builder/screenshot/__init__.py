"""Builders taking a screenshot of a page through Chromium, as a PNG, JPEG or WebP image.

:class:`HtmlScreenshotBuilder` captures an HTML page uploaded with its assets,
:class:`UrlScreenshotBuilder` the page at a URL the Gotenberg server opens, and
:class:`MarkdownScreenshotBuilder` Markdown files laid out in an HTML page. Each takes the
options of a Chromium page — cookies, headers, media, what to wait for and fail on — and
those of the image: the window, the part captured, the format. A screenshot runs no stage
and has no header or footer.
"""

from __future__ import annotations

from .html_screenshot_builder import HtmlScreenshotBuilder
from .markdown_screenshot_builder import MarkdownScreenshotBuilder
from .url_screenshot_builder import UrlScreenshotBuilder

__all__ = ["HtmlScreenshotBuilder", "MarkdownScreenshotBuilder", "UrlScreenshotBuilder"]
