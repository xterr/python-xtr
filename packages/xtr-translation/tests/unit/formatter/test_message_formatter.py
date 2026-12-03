"""Messages formatted through a translator for plurals and an ICU formatter for patterns."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from xtr_translation.formatter import (
    IntlFormatterInterface,
    MessageFormatter,
    MessageFormatterInterface,
)

if TYPE_CHECKING:
    from collections.abc import Mapping


@pytest.mark.parametrize(
    ("expected", "message", "parameters"),
    [
        ("There is one apple", "There is one apple", {}),
        ("There are 5 apples", "There are %count% apples", {"%count%": 5}),
        ("There are 5 apples", "There are {{count}} apples", {"{{count}}": 5}),
    ],
)
def test_format(expected: str, message: str, parameters: dict[str, object]) -> None:
    assert MessageFormatter().format(message, "en", parameters) == expected


def test_it_is_both_kinds_of_formatter() -> None:
    formatter = MessageFormatter()

    assert isinstance(formatter, MessageFormatterInterface)
    assert isinstance(formatter, IntlFormatterInterface)


def test_plurals_are_chosen_for_the_given_locale() -> None:
    message = "one: %count% pomme|more: %count% pommes"

    assert MessageFormatter().format(message, "fr", {"%count%": 1.5}) == "1.5 pomme"
    assert MessageFormatter().format(message, "en", {"%count%": 1.5}) == "1.5 pommes"


def test_icu_patterns_are_formatted_by_the_default_intl_formatter() -> None:
    pattern = "{n, plural, one {# file} other {# files}}"

    assert MessageFormatter().format_intl(pattern, "en", {"n": 2}) == "2 files"


class _RecordingTranslator:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Mapping[str, object] | None, str | None, str | None]] = []

    def trans(
        self,
        id: str,  # noqa: A002 — the name every translator call uses.
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        self.calls.append((id, parameters, domain, locale))
        return "translated"

    def get_locale(self) -> str:
        return "en"


class _RecordingIntlFormatter:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, Mapping[str, object] | None]] = []

    def format_intl(
        self, message: str, locale: str, parameters: Mapping[str, object] | None = None
    ) -> str:
        self.calls.append((message, locale, parameters))
        return "formatted"


def test_format_delegates_to_the_given_translator_without_a_domain() -> None:
    translator = _RecordingTranslator()

    result = MessageFormatter(translator=translator).format("hello", "fr", {"a": 1})

    assert result == "translated"
    assert translator.calls == [("hello", {"a": 1}, None, "fr")]


def test_format_intl_delegates_to_the_given_intl_formatter() -> None:
    intl_formatter = _RecordingIntlFormatter()

    result = MessageFormatter(intl_formatter=intl_formatter).format_intl("{a}", "fr", {"a": 1})

    assert result == "formatted"
    assert intl_formatter.calls == [("{a}", "fr", {"a": 1})]
