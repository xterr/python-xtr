"""Fallback chains: CLDR parents, then the locale cut short, then the configured locales."""

from __future__ import annotations

import pytest
from xtr_translation_contracts import InvalidArgumentError

from xtr_translation.locale_fallback_provider import LocaleFallbackProvider


def test_the_configured_fallback_locales_are_checked() -> None:
    with pytest.raises(InvalidArgumentError):
        _ = LocaleFallbackProvider(["en", "invalid locale!"])


def test_the_locale_asked_for_is_checked() -> None:
    with pytest.raises(InvalidArgumentError):
        _ = LocaleFallbackProvider().compute_fallback_locales("invalid locale!")


def test_a_locale_falls_back_to_itself_without_its_last_subtag() -> None:
    assert LocaleFallbackProvider().compute_fallback_locales("en_US") == ["en"]


@pytest.mark.parametrize(
    ("locale", "expected"),
    [
        pytest.param("en_150", ["en_001", "en"], id="parent of a parent"),
        pytest.param("en_AU", ["en_001", "en"], id="international english"),
        pytest.param("es_AR", ["es_419", "es"], id="latin american spanish"),
        pytest.param("pt_AO", ["pt_PT", "pt"], id="european portuguese"),
        pytest.param("pt_BR", ["pt"], id="no parent named"),
        pytest.param("zh_Hant_MO", ["zh_Hant_HK", "zh_Hant"], id="parent with a script"),
        pytest.param("en_GB_scouse", ["en_GB", "en_001", "en"], id="variant cut first"),
        pytest.param("sl_Latn_IT", ["sl_Latn", "sl"], id="usual script"),
    ],
)
def test_a_locale_falls_back_through_its_cldr_parents(locale: str, expected: list[str]) -> None:
    assert LocaleFallbackProvider().compute_fallback_locales(locale) == expected


@pytest.mark.parametrize(
    ("locale", "expected"),
    [
        pytest.param("az_Cyrl", [], id="azerbaijani in cyrillic"),
        pytest.param("sr_Latn", [], id="serbian in latin"),
        pytest.param("zh_Hant", [], id="chinese in traditional han"),
        pytest.param("sr_Latn_RS", ["sr_Latn"], id="region of serbian in latin"),
    ],
)
def test_a_script_the_language_is_not_usually_written_in_ends_the_chain(
    locale: str, expected: list[str]
) -> None:
    assert LocaleFallbackProvider().compute_fallback_locales(locale) == expected


def test_a_script_of_a_language_cldr_does_not_know_is_cut_like_any_subtag() -> None:
    assert LocaleFallbackProvider().compute_fallback_locales("qqq_Latn") == ["qqq"]


@pytest.mark.parametrize(
    ("locale", "expected"),
    [
        pytest.param("en-AU", ["en"], id="hyphenated"),
        pytest.param("sr_latn", ["sr"], id="script in lower case"),
    ],
)
def test_cldr_data_applies_only_to_a_locale_spelled_as_cldr_spells_it(
    locale: str, expected: list[str]
) -> None:
    assert LocaleFallbackProvider().compute_fallback_locales(locale) == expected


@pytest.mark.parametrize(
    ("locale", "expected"),
    [
        pytest.param("en-US", ["en"], id="hyphenated region"),
        pytest.param("sl-Latn-IT-nedis", ["sl-Latn-IT", "sl-Latn", "sl"], id="hyphenated"),
        pytest.param("sl_Latn_IT_nedis", ["sl_Latn_IT", "sl_Latn", "sl"], id="underscored"),
        pytest.param("sl-Latn_IT", ["sl-Latn", "sl"], id="both separators"),
    ],
)
def test_a_locale_is_cut_short_one_subtag_at_a_time(locale: str, expected: list[str]) -> None:
    assert LocaleFallbackProvider().compute_fallback_locales(locale) == expected


@pytest.mark.parametrize(
    ("locale", "expected"),
    [
        pytest.param("en_US.UTF-8", ["en"], id="character set"),
        pytest.param("sr_RS@latin", ["sr"], id="modifier"),
        pytest.param("de_DE.ISO8859-15@euro", ["de"], id="both"),
    ],
)
def test_a_locale_is_cut_at_an_underscore_before_a_hyphen(locale: str, expected: list[str]) -> None:
    # A hyphen inside a character set name is no subtag separator.
    assert LocaleFallbackProvider().compute_fallback_locales(locale) == expected


def test_the_configured_fallback_locales_come_after_the_chain() -> None:
    provider = LocaleFallbackProvider(["de", "fr"])

    assert provider.compute_fallback_locales("en_US") == ["en", "de", "fr"]


def test_the_locale_asked_for_is_left_out_of_the_configured_fallback_locales() -> None:
    provider = LocaleFallbackProvider(["en_US", "fr"])

    assert provider.compute_fallback_locales("en_US") == ["en", "fr"]


def test_a_locale_reached_twice_appears_once_where_it_is_first_reached() -> None:
    provider = LocaleFallbackProvider(["en", "fr"])

    assert provider.compute_fallback_locales("en_US") == ["en", "fr"]


@pytest.mark.parametrize(
    "locale",
    [
        pytest.param("az_Cyrl", id="parent is the root"),
        pytest.param("fr", id="language alone"),
        pytest.param("sr@latin", id="no separator"),
        pytest.param("-", id="separator alone"),
        pytest.param("root", id="the root itself"),
        pytest.param("", id="empty"),
    ],
)
def test_a_locale_with_nothing_more_general_falls_back_to_the_configured_locales(
    locale: str,
) -> None:
    provider = LocaleFallbackProvider(["ru"])

    assert provider.compute_fallback_locales(locale) == ["ru"]


def test_the_configured_fallback_locales_are_copied() -> None:
    fallback_locales = ["de"]
    provider = LocaleFallbackProvider(fallback_locales)

    fallback_locales.append("fr")

    assert provider.compute_fallback_locales("en") == ["de"]
