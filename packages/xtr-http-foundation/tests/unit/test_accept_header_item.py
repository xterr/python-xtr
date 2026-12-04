"""One entry of an accept header: its value, its quality and the parameters it carries."""

from __future__ import annotations

import pytest

from xtr_http_foundation import AcceptHeaderItem


@pytest.mark.parametrize(
    ("text", "value", "attributes"),
    [
        (None, "", {}),
        ("", "", {}),
        ("   ", "", {}),
        (";;;", "", {}),
        ("text/html", "text/html", {}),
        # A quoted value keeps the separators it holds
        ('"this;should,not=matter"', "this;should,not=matter", {}),
        (
            'text/plain; charset=utf-8;param="this;should,not=matter";\tfootnotes=true',
            "text/plain",
            {"charset": "utf-8", "param": "this;should,not=matter", "footnotes": "true"},
        ),
        ('"this;should,not=matter";charset=utf-8', "this;should,not=matter", {"charset": "utf-8"}),
    ],
)
def test_it_reads_an_item_from_its_text(
    text: str | None, value: str, attributes: dict[str, str]
) -> None:
    item = AcceptHeaderItem.from_string(text)

    assert (item.get_value(), item.get_attributes()) == (value, attributes)


def test_it_reads_a_parameter_written_without_a_value_as_set() -> None:
    item = AcceptHeaderItem.from_string("text/plain;flowed")

    assert item.get_attributes() == {"flowed": "1"}


def test_it_reads_parameter_names_in_lower_case() -> None:
    item = AcceptHeaderItem.from_string("text/plain;Charset=UTF-8")

    assert item.get_attributes() == {"charset": "UTF-8"}


@pytest.mark.parametrize(
    ("value", "attributes", "text"),
    [
        ("text/html", {}, "text/html"),
        (
            "text/plain",
            {"charset": "utf-8", "param": "this;should,not=matter", "footnotes": "true"},
            'text/plain; charset=utf-8; param="this;should,not=matter"; footnotes=true',
        ),
    ],
)
def test_it_writes_itself_back_as_header_text(
    value: str, attributes: dict[str, str], text: str
) -> None:
    assert str(AcceptHeaderItem(value, attributes)) == text


def test_it_writes_a_quality_below_full() -> None:
    assert str(AcceptHeaderItem("fr").set_quality(0.5)) == "fr;q=0.5"


def test_it_leaves_full_quality_unsaid() -> None:
    assert str(AcceptHeaderItem("fr", {"q": "1"})) == "fr"


def test_it_escapes_what_a_quoted_parameter_value_cannot_carry_bare() -> None:
    item = AcceptHeaderItem("text/plain", {"title": 'a "b" \\ c'})

    assert str(item) == 'text/plain; title="a \\"b\\" \\\\ c"'


def test_it_reports_the_value_it_was_built_with() -> None:
    assert AcceptHeaderItem("value").get_value() == "value"


def test_it_takes_a_new_value() -> None:
    item = AcceptHeaderItem("value")

    _ = item.set_value("new value")

    assert item.get_value() == "new value"


def test_it_starts_at_full_quality() -> None:
    assert AcceptHeaderItem("value").get_quality() == 1.0


def test_it_takes_a_new_quality() -> None:
    item = AcceptHeaderItem("value")

    _ = item.set_quality(0.5)

    assert item.get_quality() == 0.5


def test_it_reads_a_q_attribute_as_its_quality_rather_than_as_an_attribute() -> None:
    item = AcceptHeaderItem("value")

    _ = item.set_attribute("q", "0.75")

    assert item.get_quality() == 0.75
    assert not item.has_attribute("q")


@pytest.mark.parametrize(
    ("q", "quality"),
    [
        ("0.8", 0.8),
        ("1", 1.0),
        (".5", 0.5),
        ("5.", 1.0),
        ("-1", 0.0),
        ("1e999", 1.0),
        ("1e-1", 0.1),
        # Only the number the text opens with counts
        ("0.8abc", 0.8),
        ("1_0", 1.0),
        # Text that opens with no number reads as nothing wanted
        ("abc", 0.0),
        ("", 0.0),
        ("inf", 0.0),
        ("nan", 0.0),
        ("\u0663", 0.0),
    ],
)
def test_it_reads_a_quality_from_the_number_its_text_opens_with(q: str, quality: float) -> None:
    item = AcceptHeaderItem("value", {"q": q})

    assert item.get_quality() == quality


def test_it_keeps_its_place_in_the_header() -> None:
    item = AcceptHeaderItem("value")

    _ = item.set_index(3)

    assert item.get_index() == 3


def test_it_has_no_attribute_until_one_is_set() -> None:
    item = AcceptHeaderItem("value")

    assert item.get_attributes() == {}
    assert not item.has_attribute("test")
    assert item.get_attribute("test") is None
    assert item.get_attribute("test", "default") == "default"


def test_it_keeps_an_attribute_once_set() -> None:
    item = AcceptHeaderItem("value")

    _ = item.set_attribute("test", "value")

    assert item.get_attributes() == {"test": "value"}
    assert item.has_attribute("test")
    assert item.get_attribute("test") == "value"
    assert item.get_attribute("test", "default") == "value"
