from __future__ import annotations

from xtr_gotenberg.builder.screenshot import UrlScreenshotBuilder
from xtr_gotenberg.bundle import UrlScreenshotOptionsConfig


def test_it_configures_the_url_screenshot_builder() -> None:
    assert UrlScreenshotOptionsConfig.builder_class is UrlScreenshotBuilder
