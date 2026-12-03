"""A message translated later, by whichever translator and locale render it."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_translation_contracts import TranslatableInterface

from xtr_translation.loader.array_loader import ArrayLoader
from xtr_translation.translatable_message import TranslatableMessage
from xtr_translation.translator import Translator

if TYPE_CHECKING:
    from collections.abc import Mapping


def _translator(messages: Mapping[str, object], locale: str, domain: str | None) -> Translator:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", messages, locale, domain)
    return translator


@pytest.mark.parametrize(
    ("expected", "translatable", "messages"),
    [
        pytest.param(
            "La bibliothèque est super !",
            TranslatableMessage("The library is great!", {}, ""),
            {"The library is great!": "La bibliothèque est super !"},
            id="plain",
        ),
        pytest.param(
            "La bibliothèque est awesome !",
            TranslatableMessage("The library is %what%!", {"%what%": "awesome"}, ""),
            {"The library is %what%!": "La bibliothèque est %what% !"},
            id="parameter",
        ),
        pytest.param(
            "La bibliothèque est superbe !",
            TranslatableMessage(
                "The library is %what%!", {"%what%": TranslatableMessage("awesome", {}, "")}, ""
            ),
            {"The library is %what%!": "La bibliothèque est %what% !", "awesome": "superbe"},
            id="nested translatable",
        ),
    ],
)
def test_it_translates_itself(
    expected: str, translatable: TranslatableMessage, messages: Mapping[str, str]
) -> None:
    translator = _translator(messages, "fr", translatable.get_domain())

    assert translatable.trans(translator, "fr") == expected


_NESTED: dict[str, object] = {
    "library": {"is": {"great": "La bibliothèque est super!"}},
    "foo": {"bar": {"baz": "Foo Bar Baz"}, "baz": "Foo Baz"},
}


@pytest.mark.parametrize(
    ("expected", "message_id"),
    [
        ("La bibliothèque est super!", "library.is.great"),
        ("Foo Bar Baz", "foo.bar.baz"),
        ("Foo Baz", "foo.baz"),
    ],
)
def test_it_finds_a_message_nested_under_a_dotted_id(expected: str, message_id: str) -> None:
    translator = _translator(_NESTED, "fr", "")

    assert TranslatableMessage(message_id, {}, "").trans(translator, "fr") == expected


def test_its_text_is_the_message_untranslated() -> None:
    assert str(TranslatableMessage("The library is great!")) == "The library is great!"


def test_it_keeps_what_it_was_built_with() -> None:
    message = TranslatableMessage("Hello %name%", {"%name%": "Ana"}, "greetings")

    assert message.get_message() == "Hello %name%"
    assert message.get_parameters() == {"%name%": "Ana"}
    assert message.get_domain() == "greetings"


def test_it_defaults_to_no_parameters_and_the_default_domain() -> None:
    message = TranslatableMessage("Hello")

    assert message.get_parameters() == {}
    assert message.get_domain() is None


def test_its_parameters_are_a_copy() -> None:
    parameters: dict[str, object] = {"%name%": "Ana"}
    message = TranslatableMessage("Hello %name%", parameters)

    parameters["%name%"] = "Bo"

    assert message.get_parameters() == {"%name%": "Ana"}


def test_it_is_translatable() -> None:
    assert isinstance(TranslatableMessage("Hello"), TranslatableInterface)
