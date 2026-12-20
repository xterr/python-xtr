from __future__ import annotations

from xtr_csp.exception import CspError, InvalidReportError


def test_it_is_a_csp_error_and_a_value_error() -> None:
    error = InvalidReportError("the body is not JSON")

    assert isinstance(error, CspError)
    assert isinstance(error, ValueError)


def test_it_carries_the_reason() -> None:
    assert InvalidReportError("the body is not JSON").reason == "the body is not JSON"


def test_its_message_says_the_report_was_refused_and_why() -> None:
    error = InvalidReportError('"blocked-uri" is not a string')

    assert str(error) == 'invalid violation report: "blocked-uri" is not a string'
