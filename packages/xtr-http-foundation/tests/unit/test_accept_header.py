"""An accept header: the items it lists, the most wanted first."""

from __future__ import annotations

import re

import pytest

from xtr_http_foundation import AcceptHeader, AcceptHeaderItem


def _described(item: AcceptHeaderItem) -> tuple[str, float, dict[str, str]]:
    """What an item says, leaving out the place it held in the header."""
    return item.get_value(), item.get_quality(), dict(item.get_attributes())


def test_it_puts_the_most_wanted_item_first() -> None:
    header = AcceptHeader.from_string("text/plain; q=0.5, text/html, text/x-dvi; q=0.8, text/x-c")

    first = header.first()

    assert first is not None
    assert first.get_value() == "text/html"


def test_an_empty_header_has_no_first_item() -> None:
    assert AcceptHeader.from_string("").first() is None


@pytest.mark.parametrize(
    ("text", "items"),
    [
        (None, []),
        ("", []),
        (";;;", []),
        ("0", [AcceptHeaderItem("0")]),
        ("gzip", [AcceptHeaderItem("gzip")]),
        (
            "gzip,deflate,sdch",
            [AcceptHeaderItem("gzip"), AcceptHeaderItem("deflate"), AcceptHeaderItem("sdch")],
        ),
        (
            "gzip, deflate\t,sdch",
            [AcceptHeaderItem("gzip"), AcceptHeaderItem("deflate"), AcceptHeaderItem("sdch")],
        ),
        ('"this;should,not=matter"', [AcceptHeaderItem("this;should,not=matter")]),
    ],
)
def test_it_reads_its_items_from_the_header_text(
    text: str | None, items: list[AcceptHeaderItem]
) -> None:
    header = AcceptHeader.from_string(text)

    assert [_described(item) for item in header.all().values()] == [
        _described(item) for item in items
    ]


def test_it_numbers_the_items_in_the_order_the_header_lists_them() -> None:
    header = AcceptHeader.from_string("en;q=0.5, fr, de;q=0.8")

    assert [item.get_index() for item in header.all().values()] == [1, 2, 0]


def test_it_keeps_the_last_of_two_items_that_say_the_same() -> None:
    header = AcceptHeader.from_string("en;q=0.5, fr;q=0.8, en")

    assert [(item.get_value(), item.get_quality()) for item in header.all().values()] == [
        ("en", 1.0),
        ("fr", 0.8),
    ]


@pytest.mark.parametrize(
    ("items", "text"),
    [
        ([], ""),
        ([AcceptHeaderItem("gzip")], "gzip"),
        (
            [AcceptHeaderItem("gzip"), AcceptHeaderItem("deflate"), AcceptHeaderItem("sdch")],
            "gzip,deflate,sdch",
        ),
        ([AcceptHeaderItem("this;should,not=matter")], "this;should,not=matter"),
    ],
)
def test_it_writes_itself_back_as_header_text(items: list[AcceptHeaderItem], text: str) -> None:
    assert str(AcceptHeader(items)) == text


def test_it_keeps_the_items_whose_value_an_expression_finds() -> None:
    header = AcceptHeader.from_string("fr-FR,fr;q=0.8,en-US;q=0.6,en;q=0.4")

    assert list(header.filter("fr.*").all()) == ["fr-FR", "fr"]


def test_it_keeps_the_items_a_compiled_expression_finds() -> None:
    header = AcceptHeader.from_string("fr-FR,fr;q=0.8,en-US;q=0.6,en;q=0.4")

    assert list(header.filter(re.compile("^en")).all()) == ["en-US", "en"]


_SORTED: list[tuple[str, list[str]]] = [
    # The quality comes first
    ("*;q=0.3,ISO-8859-1,utf-8;q=0.7", ["ISO-8859-1", "utf-8", "*"]),
    # Equal qualities keep the order the header lists them in
    ("*;q=0.3,ISO-8859-1;q=0.7,utf-8;q=0.7", ["ISO-8859-1", "utf-8", "*"]),
    ("*;q=0.3,utf-8;q=0.7,ISO-8859-1;q=0.7", ["utf-8", "ISO-8859-1", "*"]),
    # A parameter sets one item apart from another of the same value
    (
        (
            "text/*;q=0.3, text/plain;q=0.7, text/plain;format=flowed, "
            "text/plain;format=fixed;q=0.4, */*;q=0.5"
        ),
        ["text/plain;format=flowed", "text/plain", "*/*", "text/plain;format=fixed", "text/*"],
    ),
    (
        "text/*;q=0.3, text/html;q=0.7, text/html;level=1, text/html;level=2;q=0.4, */*;q=0.5",
        ["text/html;level=1", "text/html", "*/*", "text/html;level=2", "text/*"],
    ),
]


@pytest.mark.parametrize(("text", "values"), _SORTED)
def test_it_sorts_its_items_by_quality(text: str, values: list[str]) -> None:
    header = AcceptHeader.from_string(text)

    assert list(header.all()) == values


@pytest.mark.parametrize(
    ("text", "value", "listed"),
    [
        ("en, fr;q=0.8", "fr", True),
        ("en, fr;q=0.8", "de", False),
        ("text/plain;Format=flowed", "text/plain;format=flowed", True),
        # A range is not the value it covers
        ("*", "en", False),
    ],
)
def test_it_tells_whether_it_lists_a_value(text: str, value: str, listed: bool) -> None:
    assert AcceptHeader.from_string(text).has(value) is listed


def test_it_lists_an_item_added_to_it() -> None:
    header = AcceptHeader.from_string("en")

    _ = header.add(AcceptHeaderItem("fr").set_quality(0.8))

    assert list(header.all()) == ["en", "fr"]


_QUALITIES: list[tuple[str, str, float | None]] = [
    ("text/plain;q=0.5, text/html, text/x-dvi;q=0.8, *;q=0.3", "text/xml", 0.3),
    ("text/plain;q=0.5, text/html, text/x-dvi;q=0.8, */*;q=0.3", "text/xml", 0.3),
    ("text/plain;q=0.5, text/html, text/x-dvi;q=0.8, */*;q=0.3", "text/html", 1.0),
    ("text/plain;q=0.5, text/html, text/x-dvi;q=0.8, */*;q=0.3", "text/plain", 0.5),
    ("text/plain;q=0.5, text/html, text/x-dvi;q=0.8, */*;q=0.3", "*", 0.3),
    ("text/plain;q=0.5, text/html, text/x-dvi;q=0.8, */*", "*", 1.0),
    ("text/plain;q=0.5, text/html, text/x-dvi;q=0.8, */*", "text/xml", 1.0),
    ("text/plain;q=0.5, text/html, text/x-dvi;q=0.8, */*", "text/*", 1.0),
    ("text/plain;q=0.5, text/html, text/*;q=0.8, */*", "text/*", 0.8),
    ("text/plain;q=0.5, text/html, text/*;q=0.8, */*", "text/html", 1.0),
    ("text/plain;q=0.5, text/html, text/*;q=0.8, */*", "text/x-dvi", 0.8),
    ("*;q=0.3, ISO-8859-1;q=0.7, utf-8;q=0.7", "*", 0.3),
    ("*;q=0.3, ISO-8859-1;q=0.7, utf-8;q=0.7", "utf-8", 0.7),
    ("*;q=0.3, ISO-8859-1;q=0.7, utf-8;q=0.7", "SHIFT_JIS", 0.3),
    # A parameter sets a media type apart from the same type without it
    (
        (
            "text/*;q=0.3, text/plain;q=0.7, text/plain;format=flowed, "
            "text/plain;format=fixed;q=0.4, */*;q=0.5"
        ),
        "text/plain;format=flowed",
        1.0,
    ),
    (
        "text/*;q=0.3, text/html;q=0.7, text/html;level=1, text/html;level=2;q=0.4, */*;q=0.5",
        "text/html;level=1",
        1.0,
    ),
    # Parameter names in any case
    ("text/plain;format=flowed;q=0.8, text/plain;Format=fixed", "text/plain;format=fixed", 1.0),
    ("text/plain;Charset=utf-8", "text/plain;charset=utf-8", 1.0),
    # Quoted parameter values, and one quoted in the header but not in the question
    ('text/plain;param="value with space"', 'text/plain;param="value with space"', 1.0),
    ('text/plain;param="value\\with\\backslash"', 'text/plain;param="value\\with\\backslash"', 1.0),
    ('text/plain;param="value with space"', "text/plain;param=value with space", 1.0),
    # A flag parameter, an empty value, and a flag the question lacks
    ("text/plain;flowed;q=0.9", "text/plain;flowed", 0.9),
    ("text/plain;param=", 'text/plain;param=""', 1.0),
    ("text/plain;flowed", "text/plain", None),
    # A question carrying a parameter more, or lacking one
    ("text/plain;format=flowed", "text/plain;format=flowed;charset=utf-8", 1.0),
    ("text/plain;format=flowed", "text/plain;charset=utf-8", None),
    ("text/*;format=flowed", "text/plain;format=flowed", 1.0),
    ("text/*;format=flowed", "text/plain", None),
    # The most specific range wins over a higher quality
    ("*/*;q=0.1, text/*;format=flowed;q=0.5, text/plain;q=0.8", "text/plain;format=flowed", 0.8),
    ("*/*;param=test", "text/plain;param=test", 1.0),
    ("*/*;param=test", "text/plain", None),
    # A range over values that are no media type
    ("utf-8;q=0.9, *;q=0.5", "iso-8859-1", 0.5),
    ("*;q=0.5", "en-US", 0.5),
    ("*/*;q=0.5", "utf-8", 0.5),
    # The same item twice, and a tie the count of parameters breaks
    (
        "text/plain;format=flowed;q=0.8, text/plain;format=flowed;q=0.8",
        "text/plain;format=flowed",
        0.8,
    ),
    ("text/plain;q=0.5, text/plain;format=flowed;q=0.5", "text/plain;format=flowed;extra=foo", 0.5),
    # Malformed values
    ("text", "text", 1.0),
    ("text/", "text/plain", None),
    ("", "text/plain", None),
    # A media type and a value that is no media type never cover each other
    ("en", "text/plain", None),
    ("text/html", "en", None),
    # Values in any case
    ("Text/Plain;Format=flowed", "text/plain;format=flowed", 1.0),
    ("UTF-8;q=0.9", "utf-8", 0.9),
]


@pytest.mark.parametrize(("text", "value", "quality"), _QUALITIES)
def test_it_finds_the_item_that_answers_for_a_value(
    text: str, value: str, quality: float | None
) -> None:
    item = AcceptHeader.from_string(text).get(value)

    assert (item.get_quality() if item is not None else None) == quality
