"""Reading a header into its items and their parameters, and writing parameters back."""

from __future__ import annotations

import pytest

from xtr_http_foundation._header_utils import (
    Parameter,
    combine,
    join_attributes,
    quote,
    split_items,
    split_parameters,
    unquote,
)

_ITEMS: list[tuple[str, list[list[Parameter]]]] = [
    ("foo=123, bar;; foo=456", [[("foo", "123")], [("bar", None), ("foo", "456")]]),
    # A quoted value keeps the separators it holds
    ('foo="a,b;c=d"', [[("foo", "a,b;c=d")]]),
    # A name or a value may be empty
    ("=foo,bar=", [[("", "foo")], [("bar", "")]]),
    # Separators with nothing between them are no item
    ("", []),
    (",,,", []),
    (";;;", []),
    ("foo,,,, bar", [[("foo", None)], [("bar", None)]]),
    (" , foo, bar, ", [[("foo", None)], [("bar", None)]]),
    # Quotes are taken off wherever they are, and one left open runs to the end
    ('foo "bar"', [[("foo bar", None)]]),
    ('foo, foo"bar", "baz', [[("foo", None)], [("foobar", None)], [("baz", None)]]),
    ('foo, "bar, baz', [[("foo", None)], [("bar, baz", None)]]),
    ('foo, "bar, baz\\', [[("foo", None)], [("bar, baz\\", None)]]),
    ('foo, "bar, baz\\\\', [[("foo", None)], [("bar, baz\\", None)]]),
    # Whitespace inside a value is part of it
    ("a b  c", [[("a b  c", None)]]),
    # Whitespace before a separator is not, however long the run
    ("a" + " " * 25 + ",b", [[("a", None)], [("b", None)]]),
]


@pytest.mark.parametrize(("header", "items"), _ITEMS)
def test_it_splits_a_header_into_items_and_their_parameters(
    header: str, items: list[list[Parameter]]
) -> None:
    assert split_items(header) == items


def test_it_reads_a_long_run_of_items_padded_before_their_separators() -> None:
    header = ("a" + " " * 25 + ",") * 200

    assert split_items(header) == [[("a", None)]] * 200


_PARAMETERS: list[tuple[str, list[Parameter]]] = [
    (
        "foo_cookie=foo=1&bar=2&baz=3; expires=Tue, 22-Sep-2020 06:27:09 GMT; path=/",
        [
            ("foo_cookie", "foo=1&bar=2&baz=3"),
            ("expires", "Tue, 22-Sep-2020 06:27:09 GMT"),
            ("path", "/"),
        ],
    ),
    (
        "foo_cookie=foo==; expires=Tue, 22-Sep-2020 06:27:09 GMT; path=/",
        [("foo_cookie", "foo=="), ("expires", "Tue, 22-Sep-2020 06:27:09 GMT"), ("path", "/")],
    ),
    (
        "foo_cookie=foo=; expires=Tue, 22-Sep-2020 06:27:09 GMT; path=/",
        [("foo_cookie", "foo="), ("expires", "Tue, 22-Sep-2020 06:27:09 GMT"), ("path", "/")],
    ),
    (
        'foo_cookie=foo="a=b"; expires=Tue, 22-Sep-2020 06:27:09 GMT; path=/',
        [("foo_cookie", "foo=a=b"), ("expires", "Tue, 22-Sep-2020 06:27:09 GMT"), ("path", "/")],
    ),
    ("x=1" + " " * 25 + ";y=2", [("x", "1"), ("y", "2")]),
    ("", []),
    (";;;", []),
]


@pytest.mark.parametrize(("text", "parameters"), _PARAMETERS)
def test_it_splits_one_item_into_its_parameters(text: str, parameters: list[Parameter]) -> None:
    assert split_parameters(text) == parameters


def test_it_reads_parameters_as_attributes_named_in_lower_case() -> None:
    assert combine([("foo", "123"), ("Bar", "456")]) == {"foo": "123", "bar": "456"}


def test_it_reads_a_parameter_written_without_a_value_as_set() -> None:
    assert combine([("Foo", None)]) == {"foo": "1"}


@pytest.mark.parametrize(
    ("attributes", "text"),
    [
        ({"foo": "123"}, "foo=123"),
        ({"foo": "1 2 3"}, 'foo="1 2 3"'),
        ({"foo": "1 2 3", "bar": "baz"}, 'foo="1 2 3"; bar=baz'),
    ],
)
def test_it_writes_attributes_back_as_parameters(attributes: dict[str, str], text: str) -> None:
    assert join_attributes(attributes) == text


@pytest.mark.parametrize(
    ("value", "quoted"),
    [
        ("foo", "foo"),
        ("az09!#$%&'*.^_`|~-", "az09!#$%&'*.^_`|~-"),
        ("foo bar", '"foo bar"'),
        ("foo [bar]", '"foo [bar]"'),
        ('foo "bar"', '"foo \\"bar\\""'),
        ("foo \\ bar", '"foo \\\\ bar"'),
        ("", '""'),
    ],
)
def test_it_quotes_a_value_only_when_it_is_no_plain_token(value: str, quoted: str) -> None:
    assert quote(value) == quoted


@pytest.mark.parametrize(
    ("quoted", "value"),
    [
        ("foo", "foo"),
        ("az09!#$%&'*.^_`|~-", "az09!#$%&'*.^_`|~-"),
        ('"foo bar"', "foo bar"),
        ('"foo [bar]"', "foo [bar]"),
        ('"foo \\"bar\\""', 'foo "bar"'),
        ('"foo \\"\\b\\a\\r\\""', 'foo "bar"'),
        ('"foo \\\\ bar"', "foo \\ bar"),
    ],
)
def test_it_takes_the_quotes_and_escapes_off_a_value(quoted: str, value: str) -> None:
    assert unquote(quoted) == value
