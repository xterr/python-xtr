"""A locale is refused when it holds a character no locale identifier is written with."""

from __future__ import annotations

import pytest
from xtr_translation_contracts import InvalidArgumentError

from xtr_translation.assert_valid_locale import assert_valid_locale


@pytest.mark.parametrize(
    "locale",
    [
        "",
        "en",
        "en_US",
        "en-US",
        "fr",
        "francais",
        "FR",
        "frFR",
        "fr-FR",
        "fr_FR",
        "fr.FR",
        "fr_FR.UTF8",
        "fr-FR.UTF8",
        "sr@latin",
        "root",
    ],
)
def test_a_locale_written_with_letters_digits_and_separators_passes(locale: str) -> None:
    assert_valid_locale(locale)


@pytest.mark.parametrize(
    "locale",
    [
        "fr FR",
        "français",
        "fr+en",
        "utf#8",
        "fr&en",
        "fr~FR",
        " fr",
        "fr ",
        "fr*",
        "fr/FR",
        "fr\\FR",
        "invalid locale!",
    ],
)
def test_a_locale_with_any_other_character_is_refused(locale: str) -> None:
    with pytest.raises(InvalidArgumentError):
        assert_valid_locale(locale)


def test_a_trailing_line_break_is_refused() -> None:
    # An end-of-text anchor also matches just before a final line break.
    with pytest.raises(InvalidArgumentError):
        assert_valid_locale("fr\n")


@pytest.mark.parametrize(
    "character",
    [
        pytest.param("\u212a", id="kelvin sign"),
        pytest.param("\u017f", id="long s"),
        pytest.param("\u0130", id="capital i with dot"),
        pytest.param("\u0131", id="dotless i"),
        pytest.param("\u0661", id="arabic-indic digit one"),
    ],
)
def test_a_look_alike_outside_ascii_is_refused(character: str) -> None:
    # Matched without regard to case, the first four would pass for ASCII letters.
    with pytest.raises(InvalidArgumentError):
        assert_valid_locale(f"en_{character}")
