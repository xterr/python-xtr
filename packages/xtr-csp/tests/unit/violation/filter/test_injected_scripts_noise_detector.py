from __future__ import annotations

import pytest
from xtr_http_message import ServerRequest

from xtr_csp.violation import Report
from xtr_csp.violation.filter import InjectedScriptsNoiseDetector

REQUEST = ServerRequest("POST", "https://shop.example.com/_csp/report")


def _inline(sample: str | None, **fields: str) -> Report:
    return Report(
        blocked_uri=fields.get("blocked_uri", "inline"),
        effective_directive=fields.get("effective_directive", "script-src-elem"),
        script_sample=sample,
    )


@pytest.mark.parametrize(
    "sample",
    [
        "installGlobalHook(window)",
        "var lastpass_it = 1",
        "Object.defineProperty(navigator, 'x', {})",
        "var event_id = 3",
        "window.oldSetTimeout=window.setTimeout",
        "_PostRPC()",
        "window.devToolsOptions = {}",
        "AG_onLoad = function",
        "var FuckAdBlock",
        "var BlockAdBlock",
        "onclick attribute on DIV element",
        "safeWindow:{}",
        "function abNoOp() {}",
        "var fake = 1",
        "x.Wondershare()",
        "videodownload2",
        "jq_relocation",
        "jQuery JavaScript Library",
        "jquery.base64.js",
    ],
)
def test_an_inline_script_an_extension_injects_is_noise(sample: str) -> None:
    assert InjectedScriptsNoiseDetector().match(_inline(sample), REQUEST)


@pytest.mark.parametrize("blocked_uri", ["self", "inline"])
def test_an_inline_script_is_reported_as_either_keyword(blocked_uri: str) -> None:
    report = _inline("var fake = 1", blocked_uri=blocked_uri)

    assert InjectedScriptsNoiseDetector().match(report, REQUEST)


@pytest.mark.parametrize("directive", ["script-src", "script-src-elem", "script-src-attr"])
def test_every_script_directive_reports_injected_scripts(directive: str) -> None:
    report = _inline("var fake = 1", effective_directive=directive)

    assert InjectedScriptsNoiseDetector().match(report, REQUEST)


def test_an_inline_script_of_the_page_is_not_noise() -> None:
    assert not InjectedScriptsNoiseDetector().match(_inline("start()"), REQUEST)


def test_an_inline_script_with_no_sample_is_not_noise() -> None:
    assert not InjectedScriptsNoiseDetector().match(_inline(None), REQUEST)


def test_a_blocked_url_is_not_an_injected_script() -> None:
    report = _inline("var fake = 1", blocked_uri="https://evil.example/a.js")

    assert not InjectedScriptsNoiseDetector().match(report, REQUEST)


def test_an_inline_style_is_not_an_injected_script() -> None:
    report = _inline("var fake = 1", effective_directive="style-src-elem")

    assert not InjectedScriptsNoiseDetector().match(report, REQUEST)
