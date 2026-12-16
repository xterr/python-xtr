"""The defaults of every builder taking a screenshot of an HTML page."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.screenshot import HtmlScreenshotBuilder

from ._screenshot_options_config import ScreenshotOptionsConfig

__all__ = ["HtmlScreenshotOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class HtmlScreenshotOptionsConfig(ScreenshotOptionsConfig):
    """The defaults of every builder taking a screenshot of an HTML page.

    Set on each builder ``screenshot().html()`` makes, before the code making it sets anything.
    """

    builder_class = HtmlScreenshotBuilder
