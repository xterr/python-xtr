from __future__ import annotations

import pytest

from xtr_csp.exception import InvalidReportError
from xtr_csp.violation import Report

LEGACY = {
    "csp-report": {
        "document-uri": "https://shop.example.com/books",
        "referrer": "https://search.example/",
        "blocked-uri": "https://evil.example/a.js",
        "effective-directive": "script-src-elem",
        "violated-directive": "script-src-elem",
        "original-policy": "default-src 'self'",
        "disposition": "enforce",
        "status-code": 200,
        "source-file": "https://shop.example.com/app.js",
        "line-number": 12,
        "column-number": 3,
        "script-sample": "alert(1)",
    }
}

VIOLATION = {
    "type": "csp-violation",
    "age": 53531,
    "url": "https://shop.example.com/books",
    "user_agent": "Mozilla/5.0",
    "body": {
        "documentURL": "https://shop.example.com/books",
        "referrer": "https://search.example/",
        "blockedURL": "inline",
        "effectiveDirective": "script-src-elem",
        "originalPolicy": "default-src 'self'; report-to csp",
        "disposition": "enforce",
        "statusCode": 200,
        "sourceFile": "https://shop.example.com/app.js",
        "lineNumber": 1441,
        "columnNumber": 59,
        "sample": "alert(1)",
    },
}


def test_a_legacy_report_reads_every_field() -> None:
    assert Report.from_legacy(LEGACY) == Report(
        document_uri="https://shop.example.com/books",
        referrer="https://search.example/",
        blocked_uri="https://evil.example/a.js",
        effective_directive="script-src-elem",
        violated_directive="script-src-elem",
        original_policy="default-src 'self'",
        disposition="enforce",
        status_code=200,
        source_file="https://shop.example.com/app.js",
        line_number=12,
        column_number=3,
        script_sample="alert(1)",
    )


def test_a_legacy_report_without_an_effective_directive_takes_the_violated_ones_name() -> None:
    report = Report.from_legacy({"csp-report": {"violated-directive": "script-src 'self'"}})

    assert report.effective_directive == "script-src"


def test_a_legacy_report_keeps_the_effective_directive_it_was_sent() -> None:
    report = Report.from_legacy(
        {"csp-report": {"effective-directive": "img-src", "violated-directive": "default-src"}}
    )

    assert report.effective_directive == "img-src"


def test_a_legacy_report_with_no_directive_has_none() -> None:
    assert Report.from_legacy({"csp-report": {}}).effective_directive is None


def test_a_legacy_report_reads_a_null_field_as_absent() -> None:
    assert Report.from_legacy({"csp-report": {"source-file": None}}).source_file is None


def test_a_body_without_a_csp_report_is_refused() -> None:
    with pytest.raises(InvalidReportError, match="csp-report"):
        _ = Report.from_legacy({"report": {}})


def test_a_csp_report_that_is_not_an_object_is_refused() -> None:
    with pytest.raises(InvalidReportError, match="csp-report"):
        _ = Report.from_legacy({"csp-report": ["blocked-uri"]})


def test_a_legacy_text_field_that_is_not_text_is_refused() -> None:
    with pytest.raises(InvalidReportError, match="blocked-uri"):
        _ = Report.from_legacy({"csp-report": {"blocked-uri": 42}})


@pytest.mark.parametrize("value", ["12", True, 1.5])
def test_a_legacy_number_field_that_is_not_a_whole_number_is_refused(value: object) -> None:
    with pytest.raises(InvalidReportError, match="line-number"):
        _ = Report.from_legacy({"csp-report": {"line-number": value}})


def test_a_reporting_api_violation_reads_every_field_of_its_body() -> None:
    assert Report.from_reporting_api([VIOLATION]) == (
        Report(
            document_uri="https://shop.example.com/books",
            referrer="https://search.example/",
            blocked_uri="inline",
            effective_directive="script-src-elem",
            original_policy="default-src 'self'; report-to csp",
            disposition="enforce",
            status_code=200,
            source_file="https://shop.example.com/app.js",
            line_number=1441,
            column_number=59,
            script_sample="alert(1)",
        ),
    )


def test_the_reporting_api_names_no_violated_directive() -> None:
    (report,) = Report.from_reporting_api([VIOLATION])

    assert report.violated_directive is None


def test_reports_of_another_type_are_left_out() -> None:
    deprecation = {"type": "deprecation", "body": {"id": "x"}}

    assert Report.from_reporting_api([deprecation, VIOLATION, deprecation]) == (
        Report.from_reporting_api([VIOLATION])
    )


def test_every_violation_of_a_batch_is_read_in_order() -> None:
    other = {**VIOLATION, "body": {"blockedURL": "https://cdn.example/b.js"}}

    reports = Report.from_reporting_api([VIOLATION, other])

    assert [report.blocked_uri for report in reports] == ["inline", "https://cdn.example/b.js"]


def test_an_empty_batch_holds_no_report() -> None:
    assert Report.from_reporting_api([]) == ()


def test_a_batch_item_that_is_not_an_object_is_refused() -> None:
    with pytest.raises(InvalidReportError, match="not an object"):
        _ = Report.from_reporting_api(["csp-violation"])


def test_a_violation_without_a_body_object_is_refused() -> None:
    with pytest.raises(InvalidReportError, match="body"):
        _ = Report.from_reporting_api([{"type": "csp-violation", "body": "inline"}])


def test_a_reporting_api_field_of_the_wrong_type_is_refused() -> None:
    with pytest.raises(InvalidReportError, match="statusCode"):
        _ = Report.from_reporting_api([{"type": "csp-violation", "body": {"statusCode": "200"}}])
