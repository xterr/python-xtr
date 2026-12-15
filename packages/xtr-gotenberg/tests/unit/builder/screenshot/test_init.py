from __future__ import annotations

from xtr_gotenberg.builder import screenshot


def test_every_exported_name_resolves() -> None:
    assert [name for name in screenshot.__all__ if not hasattr(screenshot, name)] == []


def test_it_exports_the_screenshot_builders() -> None:
    assert sorted(screenshot.__all__) == [
        "HtmlScreenshotBuilder",
        "MarkdownScreenshotBuilder",
        "UrlScreenshotBuilder",
    ]
