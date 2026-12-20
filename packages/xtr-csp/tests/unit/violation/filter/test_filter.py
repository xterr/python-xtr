from __future__ import annotations

from xtr_http_message import ServerRequest

from xtr_csp.violation import Report
from xtr_csp.violation.filter import (
    CustomRulesNoiseDetector,
    Filter,
    InjectedScriptsNoiseDetector,
    SchemesNoiseDetector,
)

REQUEST = ServerRequest("POST", "https://shop.example.com/_csp/report")
EXTENSION = Report(blocked_uri="chrome-extension://abcdef/x.js", effective_directive="script-src")
DISMISSED = Report(blocked_uri="https://ads.example/x.js", effective_directive="script-src")
GENUINE = Report(blocked_uri="https://evil.example/a.js", effective_directive="script-src")

EVERY_DETECTOR = Filter(
    [
        InjectedScriptsNoiseDetector(),
        SchemesNoiseDetector(),
        CustomRulesNoiseDetector({"ads.example": ("*",)}),
    ]
)


def test_a_report_any_detector_tells_is_noise_is_filtered_out() -> None:
    assert [EVERY_DETECTOR.filter(report, REQUEST) for report in (EXTENSION, DISMISSED)] == [
        True,
        True,
    ]


def test_a_report_no_detector_tells_is_noise_is_kept() -> None:
    assert not EVERY_DETECTOR.filter(GENUINE, REQUEST)


def test_with_no_detector_every_report_is_kept() -> None:
    assert not Filter([]).filter(EXTENSION, REQUEST)
