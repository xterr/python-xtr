from __future__ import annotations

from typing import Final

import pytest

from xtr_gotenberg.testing import RecordedCall, RecordedPart

_CALL: Final = RecordedCall(
    "forms/chromium/convert/html",
    {"Gotenberg-Output-Filename": "invoice"},
    (
        RecordedPart("files", "index.html", "text/html", b"<p>Hi</p>"),
        RecordedPart("landscape", None, None, "false"),
        RecordedPart("scale", None, None, "1.5"),
    ),
)


def _failure_lines(failure: pytest.ExceptionInfo[AssertionError]) -> list[str]:
    return str(failure.value).splitlines()


def test_a_form_field_holding_the_value_passes() -> None:
    _CALL.assert_form_field_equals("landscape", "false")


def test_a_form_field_holding_another_value_fails_with_the_value_replaced_in_the_diff() -> None:
    with pytest.raises(AssertionError) as failure:
        _CALL.assert_form_field_equals("landscape", "true")

    lines = _failure_lines(failure)
    assert "-landscape = 'false'" in lines
    assert "+landscape = 'true'" in lines
    assert " scale = '1.5'" in lines


def test_a_form_field_never_sent_fails_with_the_field_added_in_the_diff() -> None:
    with pytest.raises(AssertionError) as failure:
        _CALL.assert_form_field_equals("paperWidth", "8.5in")

    assert "+paperWidth = '8.5in'" in _failure_lines(failure)


def test_files_sent_under_a_name_are_no_form_field_of_that_name() -> None:
    with pytest.raises(AssertionError):
        _CALL.assert_form_field_equals("files", "index.html")


def test_a_failure_names_the_route_the_call_went_to() -> None:
    with pytest.raises(AssertionError, match="forms/chromium/convert/html"):
        _CALL.assert_form_field_equals("landscape", "true")


def test_a_file_sent_under_the_field_passes() -> None:
    _CALL.assert_file_part_present("files", "index.html")


def test_a_file_never_sent_fails_with_the_file_added_in_the_diff() -> None:
    with pytest.raises(AssertionError) as failure:
        _CALL.assert_file_part_present("files", "header.html")

    assert "+files = file 'header.html'" in _failure_lines(failure)


def test_a_file_sent_under_another_field_fails() -> None:
    with pytest.raises(AssertionError):
        _CALL.assert_file_part_present("archives", "index.html")


def test_a_header_holding_the_value_passes_whatever_the_case_of_its_name() -> None:
    _CALL.assert_header_equals("gotenberg-output-filename", "invoice")


def test_a_header_holding_another_value_fails_with_the_value_replaced_in_the_diff() -> None:
    with pytest.raises(AssertionError) as failure:
        _CALL.assert_header_equals("Gotenberg-Output-Filename", "receipt")

    lines = _failure_lines(failure)
    assert "-Gotenberg-Output-Filename: 'invoice'" in lines
    assert "+Gotenberg-Output-Filename: 'receipt'" in lines


def test_a_header_never_sent_fails_with_the_header_added_in_the_diff() -> None:
    with pytest.raises(AssertionError) as failure:
        _CALL.assert_header_equals("Gotenberg-Trace", "job-1")

    lines = _failure_lines(failure)
    assert " Gotenberg-Output-Filename: 'invoice'" in lines
    assert "+Gotenberg-Trace: 'job-1'" in lines
