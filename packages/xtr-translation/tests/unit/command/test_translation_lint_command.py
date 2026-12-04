"""``lint:translations``: every message of every locale formatted once, the broken ones listed.

The upstream cases come first; completion is not ported, the console completing nothing. The
rest pin the default locales, the empty case and what a translator must expose.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_console import ExitCode

from tests.support.built_command import command_tester
from xtr_translation import ArrayLoader, IdentityTranslator, Translator
from xtr_translation.command import TranslationLintCommand
from xtr_translation.exception import InvalidArgumentError

if TYPE_CHECKING:
    from xtr_console import CommandTester

pytestmark = pytest.mark.anyio

_APPLES_EN = """{apples, plural,
    =0    {There are no apples}
    =1    {There is one apple...}
    other {There are # apples!}
}"""
_APPLES_FR = """{apples, plural,
    =0    {Il n'y a pas de pommes}
    =1    {Il y a une pomme}
    other {Il y a # pommes !}
}"""


def _translator() -> Translator:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    return translator


def _tester(translator: Translator, enabled_locales: tuple[str, ...]) -> CommandTester:
    return command_tester(
        TranslationLintCommand(translator, enabled_locales=enabled_locales), "lint:translations"
    )


def _normalized(tester: CommandTester) -> str:
    """Return what was printed, each line without its trailing spaces."""
    return "\n".join(line.rstrip() for line in tester.display.splitlines())


def _rows(tester: CommandTester) -> list[list[str]]:
    """Return the cells of each line printed, as a table draws them."""
    return [
        [cell.strip() for cell in line.strip().strip("│").split("│")]
        for line in tester.display.splitlines()
    ]


async def test_correct_translations_pass() -> None:
    translator = _translator()
    translator.add_resource("array", {"hello": "Hello!"}, "en", "messages")
    translator.add_resource(
        "array",
        {"hello_name": "Hello {name}!", "num_of_apples": _APPLES_EN},
        "en",
        "messages+intl-icu",
    )
    translator.add_resource("array", {"hello": "Bonjour !"}, "fr", "messages")
    translator.add_resource(
        "array",
        {"hello_name": "Bonjour {name} !", "num_of_apples": _APPLES_FR},
        "fr",
        "messages+intl-icu",
    )
    tester = _tester(translator, ("en", "fr"))

    code = await tester.execute()

    assert code == ExitCode.SUCCESS
    assert "[OK] All translations are valid." in tester.display


async def test_malformed_icu_translations_fail_with_each_listed() -> None:
    translator = _translator()
    translator.add_resource("array", {"hello": "Hello!"}, "en", "messages")
    translator.add_resource(
        "array",
        {
            "hello_name": "Hello {name}!",
            # No "other" case.
            "num_of_apples": "{apples, plural, =0 {There are no apples} =1 {There is one}}",
        },
        "en",
        "messages+intl-icu",
    )
    translator.add_resource("array", {"hello": "Bonjour !"}, "fr", "messages")
    translator.add_resource(
        "array",
        {
            # No closing brace.
            "hello_name": "Bonjour {name !",
            # "other" translated.
            "num_of_apples": "{apples, plural, =0 {Pas de pommes} =1 {Une pomme} autre {#}}",
        },
        "fr",
        "messages+intl-icu",
    )
    tester = _tester(translator, ("en", "fr"))

    code = await tester.execute()

    assert code == ExitCode.FAILURE
    display = _normalized(tester)
    rows = _rows(tester)
    assert ["en", "messages", "No"] in rows
    assert ["fr", "messages", "No"] in rows
    assert 'Errors for locale "en" and domain "messages"' in display
    assert 'Errors for locale "fr" and domain "messages"' in display
    en_errors = display.split('Errors for locale "en"')[1].split('Errors for locale "fr"')[0]
    assert 'Translation key "num_of_apples" is invalid:' in en_errors
    assert "[ERROR] Invalid message format: " in en_errors
    assert "U_DEFAULT_KEYWORD_MISSING" in en_errors
    fr_errors = display.split('Errors for locale "fr"')[1]
    assert 'Translation key "hello_name" is invalid:' in fr_errors
    assert "U_PATTERN_SYNTAX_ERROR" in fr_errors
    assert 'Translation key "num_of_apples" is invalid:' in fr_errors


async def test_markup_in_a_broken_key_is_printed_as_written() -> None:
    translator = _translator()
    translator.add_resource(
        "array", {"[bold]invalid_key[/bold]": "{unclosed"}, "en", "messages+intl-icu"
    )
    tester = _tester(translator, ("en",))

    code = await tester.execute()

    assert code == ExitCode.FAILURE
    assert 'Translation key "[bold]invalid_key[/bold]" is invalid:' in tester.display


async def test_a_locale_without_any_message_is_valid() -> None:
    tester = _tester(_translator(), ("en",))

    code = await tester.execute()

    assert code == ExitCode.SUCCESS
    assert ["en", "", "Yes"] in _rows(tester)
    assert "[OK] All translations are valid." in tester.display


async def test_without_any_locale_it_finds_nothing_to_lint() -> None:
    translator = _translator()
    translator.add_resource("array", {"hello": "Hello!"}, "en", "messages")
    tester = _tester(translator, ())

    code = await tester.execute()

    assert code == ExitCode.SUCCESS
    assert "No translation files were found." in tester.display


async def test_the_locale_option_replaces_the_enabled_locales() -> None:
    translator = _translator()
    translator.add_resource("array", {"hello": "Hello!"}, "en", "messages")
    translator.add_resource("array", {"hello": "{broken"}, "fr", "messages+intl-icu")
    tester = _tester(translator, ("fr",))

    code = await tester.execute(["--locale", "en"])

    assert code == ExitCode.SUCCESS
    locales = [row[0] for row in _rows(tester)]
    assert "en" in locales
    assert "fr" not in locales


async def test_empty_enabled_locales_are_left_out() -> None:
    translator = _translator()
    translator.add_resource("array", {"hello": "Hello!"}, "en", "messages")
    tester = _tester(translator, ("", "en"))

    code = await tester.execute()

    assert code == ExitCode.SUCCESS
    assert "[OK] All translations are valid." in tester.display


def test_a_translator_without_catalogues_is_refused() -> None:
    with pytest.raises(InvalidArgumentError) as raised:
        _ = TranslationLintCommand(IdentityTranslator())

    assert str(raised.value) == (
        'The translator "IdentityTranslator" has no catalogues to lint: it must also implement '
        "TranslatorBagInterface."
    )
