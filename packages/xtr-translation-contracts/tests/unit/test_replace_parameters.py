"""Parameter replacement: every name at once, longest first, values written as text."""

from __future__ import annotations

from xtr_translation_contracts import replace_parameters


def test_every_parameter_is_replaced() -> None:
    result = replace_parameters("%greeting% %name%", {"%greeting%": "Hello", "%name%": "Ana"})

    assert result == "Hello Ana"


def test_the_longest_name_wins_at_each_position() -> None:
    assert replace_parameters("%names%", {"%name%": "one", "%names%": "many"}) == "many"


def test_replaced_text_is_not_scanned_again() -> None:
    assert replace_parameters("hi", {"hi": "bye", "bye": "hi"}) == "bye"


def test_values_are_written_as_text() -> None:
    assert replace_parameters("%count% items", {"%count%": 5}) == "5 items"


def test_a_name_needs_no_delimiters() -> None:
    assert replace_parameters("a b", {"a": "1", "b": "2"}) == "1 2"


def test_an_empty_name_is_ignored() -> None:
    assert replace_parameters("abc", {"": "x"}) == "abc"


def test_no_parameters_leaves_the_message_as_it_is() -> None:
    assert replace_parameters("abc", {}) == "abc"
