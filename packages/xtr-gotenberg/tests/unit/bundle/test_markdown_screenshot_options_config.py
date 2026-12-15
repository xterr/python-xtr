from __future__ import annotations

from xtr_gotenberg.builder.screenshot import MarkdownScreenshotBuilder
from xtr_gotenberg.bundle import MarkdownScreenshotOptionsConfig


def test_it_configures_the_markdown_screenshot_builder() -> None:
    assert MarkdownScreenshotOptionsConfig.builder_class is MarkdownScreenshotBuilder
