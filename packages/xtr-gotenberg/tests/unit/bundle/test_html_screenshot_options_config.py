from __future__ import annotations

from xtr_gotenberg.builder.screenshot import HtmlScreenshotBuilder
from xtr_gotenberg.bundle import HtmlScreenshotOptionsConfig


def test_it_configures_the_html_screenshot_builder() -> None:
    assert HtmlScreenshotOptionsConfig.builder_class is HtmlScreenshotBuilder
