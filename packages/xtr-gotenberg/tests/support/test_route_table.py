"""The routes of the field table, and how a field tells a value sent the wrong way."""

from __future__ import annotations

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.route_table import table_route

_PDF = MultipartFile(b"%PDF", "a.pdf")


def _problem(path: str, field: str, value: str | tuple[MultipartFile, ...]) -> str | None:
    return table_route(path).fields[field].problem(value)


def test_a_route_the_table_does_not_list_is_refused() -> None:
    with pytest.raises(AssertionError, match="/forms/pdf/splt"):
        _ = table_route("/forms/pdf/splt")


def test_a_route_lists_the_fields_it_requires() -> None:
    assert table_route("/forms/pdf/stamp-text").required == ("files", "text")


def test_a_route_lists_the_headers_it_reads() -> None:
    assert table_route("/forms/pdf/info").headers == {"Gotenberg-Trace", "traceparent", "baggage"}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("files", (_PDF,)),
        ("downloadFrom", '[{"url":"https://files.example.com/a.pdf"}]'),
        ("every", "2"),
        ("every", "-1"),
        ("ranges", '["1","2-3"]'),
        ("dropSignatures", "false"),
    ],
)
def test_a_value_sent_the_way_the_field_reads_it_passes(
    field: str, value: str | tuple[MultipartFile, ...]
) -> None:
    assert _problem("/forms/pdf/split", field, value) is None


@pytest.mark.parametrize(
    ("field", "value", "problem"),
    [
        ("files", "a.pdf", "where files are read"),
        ("every", (_PDF,), "where text is read"),
        ("every", "2.5", "integer"),
        ("every", "true", "integer"),
        ("dropSignatures", "1", "true or false"),
        ("ranges", "1,2-3", "not JSON"),
        ("ranges", '{"1":"2"}', "not a JSON array"),
        ("ranges", "[1,2]", "not a JSON string"),
        ("downloadFrom", '["https://files.example.com/a.pdf"]', "not a JSON object"),
    ],
)
def test_a_value_sent_the_wrong_way_is_told(
    field: str, value: str | tuple[MultipartFile, ...], problem: str
) -> None:
    assert problem in str(_problem("/forms/pdf/split", field, value))


@pytest.mark.parametrize(
    ("field", "value", "problem"),
    [
        ("fontSize", "large", "a number"),
        ("fontSize", "nan", "a number"),
        ("position", "middle", "top-left"),
        ("text", '["DRAFT"]', "plain text"),
    ],
)
def test_text_sent_the_wrong_way_is_told(field: str, value: str, problem: str) -> None:
    assert problem in str(_problem("/forms/pdf/stamp-text", field, value))


@pytest.mark.parametrize("value", ["12", "-1.5", "0.25", "1e3"])
def test_a_number_is_read_as_gotenberg_parses_one(value: str) -> None:
    assert _problem("/forms/pdf/stamp-text", "fontSize", value) is None


def test_the_files_a_stage_reads_may_go_to_a_route_taking_stages_but_documenting_no_files() -> None:
    assert _problem("/forms/chromium/convert/url", "files", (_PDF,)) is None


def test_a_field_gotenberg_takes_repeated_may_hold_a_json_array_of_what_it_takes() -> None:
    assert _problem("/forms/pdf/remediate", "profile", '["PDF/A-2b","PDF/UA-1"]') is None


def test_a_repeated_field_holding_what_it_does_not_take_is_told() -> None:
    assert "'PDF/A-9'" in str(_problem("/forms/pdf/remediate", "profile", '["PDF/A-9"]'))


def test_an_integer_from_a_set_is_checked_against_it() -> None:
    problem = _problem("/forms/libreoffice/convert", "nativeMaxImageResolution", "100")

    assert "one of" in str(problem)
