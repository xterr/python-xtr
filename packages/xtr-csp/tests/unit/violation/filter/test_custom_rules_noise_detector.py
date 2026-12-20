from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from xtr_http_message import ServerRequest

from xtr_csp.exception import InvalidConfigurationError
from xtr_csp.violation import Report
from xtr_csp.violation.filter import CustomRulesNoiseDetector

if TYPE_CHECKING:
    from collections.abc import Mapping

REQUEST = ServerRequest("POST", "https://shop.example.com/_csp/report")


def _blocked(uri: str | None, directive: str | None = "script-src-elem") -> Report:
    return Report(blocked_uri=uri, effective_directive=directive)


def _dismisses(dismiss: Mapping[str, tuple[str, ...]], report: Report) -> bool:
    return CustomRulesNoiseDetector(dismiss).match(report, REQUEST)


def test_a_dismissed_domain_is_noise_for_the_directives_it_names() -> None:
    dismiss = {"ads.example": ("script-src-elem", "img-src")}

    assert _dismisses(dismiss, _blocked("https://ads.example/pixel.js"))


def test_a_dismissed_domain_is_not_noise_for_another_directive() -> None:
    dismiss = {"ads.example": ("img-src",)}

    assert not _dismisses(dismiss, _blocked("https://ads.example/pixel.js"))


def test_a_star_dismisses_the_domain_for_every_directive() -> None:
    assert _dismisses({"ads.example": ("*",)}, _blocked("https://ads.example/x", "font-src"))


def test_a_domain_is_the_host_of_the_blocked_url_in_any_case() -> None:
    assert _dismisses({"Ads.Example": ("*",)}, _blocked("https://ADS.example:8443/a/b?c"))


def test_a_domain_is_matched_exactly_not_as_a_suffix() -> None:
    assert not _dismisses({"ads.example": ("*",)}, _blocked("https://cdn.ads.example/a.js"))


def test_a_blocked_keyword_is_its_own_domain() -> None:
    assert _dismisses({"inline": ("script-src-elem",)}, _blocked("inline"))


def test_an_unreadable_url_is_matched_as_written() -> None:
    assert _dismisses({"http://[::1": ("*",)}, _blocked("http://[::1"))


def test_a_regular_expression_between_slashes_is_searched_in_the_blocked_url() -> None:
    dismiss = {r"/^https:\/\/cdn\.[a-z]+\.example\//": ("*",)}

    assert _dismisses(dismiss, _blocked("https://cdn.tracker.example/t.js"))


def test_a_regular_expression_that_does_not_match_is_not_noise() -> None:
    dismiss = {r"/^https:\/\/cdn\./": ("*",)}

    assert not _dismisses(dismiss, _blocked("https://shop.example.com/a.js"))


def test_a_report_naming_no_directive_is_not_noise() -> None:
    assert not _dismisses({"ads.example": ("*",)}, _blocked("https://ads.example/a", None))


def test_a_report_blocking_nothing_named_is_not_noise() -> None:
    assert not _dismisses({"/./": ("*",), "ads.example": ("*",)}, _blocked(None))


def test_no_rule_dismisses_nothing() -> None:
    assert not _dismisses({}, _blocked("https://ads.example/a"))


@pytest.mark.parametrize("pattern", ["", "/", "/^https:", "/[/"])
def test_a_rule_that_is_neither_a_domain_nor_a_regular_expression_is_refused(
    pattern: str,
) -> None:
    with pytest.raises(InvalidConfigurationError, match="dismiss"):
        _ = CustomRulesNoiseDetector({pattern: ("*",)})


def test_a_rule_naming_no_directive_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape("ads.example")):
        _ = CustomRulesNoiseDetector({"ads.example": ()})
