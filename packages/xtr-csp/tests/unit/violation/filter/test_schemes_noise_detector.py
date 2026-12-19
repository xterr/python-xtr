from __future__ import annotations

import pytest
from xtr_http_message import ServerRequest

from xtr_csp.violation import Report
from xtr_csp.violation.filter import SchemesNoiseDetector

REQUEST = ServerRequest("POST", "https://shop.example.com/_csp/report")


def _matches(blocked_uri: str | None) -> bool:
    return SchemesNoiseDetector().match(Report(blocked_uri=blocked_uri), REQUEST)


@pytest.mark.parametrize(
    "blocked_uri",
    [
        "chrome-extension://abcdef/content.js",
        "moz-extension://1234/inject.js",
        "safari-extension://com.example/x.js",
        "safari-web-extension://4567/x.js",
        "ms-browser-extension://x/y.js",
        "about:blank",
        "view-source:https://shop.example.com/",
        "resource://gre/modules/x.js",
        "chromeinvokeimmediate://x",
        "chromenull://",
        "webviewprogressproxy://x",
        "mxaddon-pkg://x",
        "jar:file:///x.jar!/y.js",
        "symres://x",
    ],
)
def test_a_resource_a_browser_or_an_extension_loaded_is_noise(blocked_uri: str) -> None:
    assert _matches(blocked_uri)


def test_the_scheme_is_matched_in_any_case() -> None:
    assert _matches("Chrome-Extension://abcdef/content.js")


@pytest.mark.parametrize(
    "blocked_uri",
    ["https://evil.example/a.js", "data:text/javascript,alert(1)", "inline", "eval", None],
)
def test_a_resource_the_page_itself_loaded_is_not_noise(blocked_uri: str | None) -> None:
    assert not _matches(blocked_uri)


def test_a_scheme_only_starting_like_an_extension_is_not_noise() -> None:
    assert not _matches("chrome-extension-store://x")
