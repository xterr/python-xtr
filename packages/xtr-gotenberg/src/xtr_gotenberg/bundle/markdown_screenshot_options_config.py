"""The defaults of every builder taking a screenshot of Markdown files."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.screenshot import MarkdownScreenshotBuilder

from ._screenshot_options_config import ScreenshotOptionsConfig

__all__ = ["MarkdownScreenshotOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class MarkdownScreenshotOptionsConfig(ScreenshotOptionsConfig):
    """The defaults of every builder taking a screenshot of Markdown files.

    Set on each builder ``screenshot().markdown()`` makes, before the code making it sets anything.
    """

    builder_class = MarkdownScreenshotBuilder
