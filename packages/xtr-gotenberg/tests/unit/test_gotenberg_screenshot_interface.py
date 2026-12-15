from __future__ import annotations

from typing import TYPE_CHECKING, get_protocol_members

from tests.support.facade_services import FacadeServices
from xtr_gotenberg import GotenbergScreenshotInterface

if TYPE_CHECKING:
    from xtr_gotenberg import GotenbergScreenshot
    from xtr_gotenberg.builder.screenshot import (
        HtmlScreenshotBuilder,
        MarkdownScreenshotBuilder,
        UrlScreenshotBuilder,
    )


class _Screenshots:
    """A facade written without the interface, which still satisfies it by shape."""

    def __init__(self) -> None:
        self._facade: GotenbergScreenshot = FacadeServices().gotenberg_screenshot()

    def html(self) -> HtmlScreenshotBuilder:
        return self._facade.html()

    def url(self) -> UrlScreenshotBuilder:
        return self._facade.url()

    def markdown(self) -> MarkdownScreenshotBuilder:
        return self._facade.markdown()


def test_it_offers_one_method_per_screenshot_route() -> None:
    assert sorted(get_protocol_members(GotenbergScreenshotInterface)) == ["html", "markdown", "url"]


def test_a_structural_match_satisfies_the_interface() -> None:
    assert isinstance(_Screenshots(), GotenbergScreenshotInterface)


def test_a_class_without_markdown_does_not_satisfy_the_interface() -> None:
    class _NoMarkdown:
        def html(self) -> HtmlScreenshotBuilder:
            return FacadeServices().gotenberg_screenshot().html()

        def url(self) -> UrlScreenshotBuilder:
            return FacadeServices().gotenberg_screenshot().url()

    assert not isinstance(_NoMarkdown(), GotenbergScreenshotInterface)
