"""The defaults of the builder of each route taking a screenshot."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import final

from .html_screenshot_options_config import HtmlScreenshotOptionsConfig
from .markdown_screenshot_options_config import MarkdownScreenshotOptionsConfig
from .url_screenshot_options_config import UrlScreenshotOptionsConfig

__all__ = ["ScreenshotDefaultOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ScreenshotDefaultOptionsConfig:
    """The defaults of the builder of each route taking a screenshot.

    One field per method of :class:`~xtr_gotenberg.GotenbergScreenshot`, named after it,
    holding the defaults every builder that method makes starts from; with nothing configured,
    none.
    """

    html: HtmlScreenshotOptionsConfig = field(default_factory=HtmlScreenshotOptionsConfig)
    url: UrlScreenshotOptionsConfig = field(default_factory=UrlScreenshotOptionsConfig)
    markdown: MarkdownScreenshotOptionsConfig = field(
        default_factory=MarkdownScreenshotOptionsConfig
    )
