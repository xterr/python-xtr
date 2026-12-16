"""The defaults of every builder taking a screenshot of the page at a URL."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.screenshot import UrlScreenshotBuilder

from ._screenshot_options_config import ScreenshotOptionsConfig

__all__ = ["UrlScreenshotOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UrlScreenshotOptionsConfig(ScreenshotOptionsConfig):
    """The defaults of every builder taking a screenshot of the page at a URL.

    Set on each builder ``screenshot().url()`` makes, before the code making it sets anything.
    """

    builder_class = UrlScreenshotBuilder
