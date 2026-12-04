"""The languages a request asks for, and the one an application answers it in."""

from __future__ import annotations

import pytest
from xtr_http_message import ServerRequest

from xtr_http_foundation import languages, preferred_language


def _asking(accept_language: str | None) -> ServerRequest:
    headers = {} if accept_language is None else {"Accept-Language": accept_language}
    return ServerRequest("GET", "https://example.com/", headers)


_LANGUAGES: list[tuple[str | None, list[str]]] = [
    (None, []),
    ("zh, en-us; q=0.8, en; q=0.6", ["zh", "en_US", "en"]),
    # The weights order the languages, not the header
    ("zh, en-us; q=0.6, en; q=0.8", ["zh", "en", "en_US"]),
    # Equal weights keep the order the header lists them in
    ("zh, en, en-us", ["zh", "en", "en_US"]),
    ("zh; q=0.6, en, en-us; q=0.6", ["en", "zh", "en_US"]),
    # A language registered outside the standard list, under its "i-" prefix
    ("zh, i-cherokee; q=0.6", ["zh", "cherokee"]),
    # Variants, extensions and private use are left out
    (
        (
            "pt-BR-u-ca-gregory-nu-latn, hy-Latn-IT-arevela, "
            "zh-Hans-TW-fonapi-u-islamcal-x-AZE-derbend; q=0.6"
        ),
        ["pt_BR", "hy_Latn_IT", "zh_Hans_TW"],
    ),
    ("en-us, en-ca, en-gb, en", ["en_US", "en_CA", "en_GB", "en"]),
    # Text that names no language comes back as it was sent
    ("123", ["123"]),
]


@pytest.mark.parametrize(("accept_language", "expected"), _LANGUAGES)
def test_it_lists_the_languages_a_request_asks_for(
    accept_language: str | None, expected: list[str]
) -> None:
    assert languages(_asking(accept_language)) == expected


def test_it_lists_a_language_once_however_often_it_is_asked_for() -> None:
    assert languages(_asking("en-US, en_us;q=0.5, fr, EN-us")) == ["en_US", "fr"]


def test_it_reads_every_accept_language_header_the_request_carries() -> None:
    request = ServerRequest("GET", "https://example.com/", {"Accept-Language": ["fr", "de;q=0.5"]})

    assert languages(request) == ["fr", "de"]


def test_a_request_asking_for_nothing_prefers_nothing() -> None:
    assert preferred_language(_asking(None)) is None


def test_a_language_the_request_refuses_is_never_picked() -> None:
    assert preferred_language(_asking("fr;q=0, de"), ["en", "fr"]) == "en"
    assert preferred_language(_asking("fr;q=0, de")) == "de"


_PREFERRED: list[tuple[str | None, str | None, list[str]]] = [
    # With no locales to choose from, the first language asked for
    ("es_PA", "es-pa, en-us; q=0.8, en; q=0.6", []),
    (None, None, []),
    # Asked for nothing, the first locale
    ("fr", None, ["fr", "en"]),
    ("en", None, ["en", "fr"]),
    ("fr_CH", None, ["fr-ch", "fr-fr"]),
    # An exact match
    ("en_US", "zh, en-us; q=0.8, en; q=0.6", ["en", "en-us"]),
    # A language asked for first wins over an exact match asked for later
    ("fr_FR", "ja-JP,fr_CA;q=0.7,fr;q=0.5,en_US;q=0.3", ["en_US", "fr_FR"]),
    ("en", "zh, en-us; q=0.8, en; q=0.6", ["fr", "en"]),
    ("en", "zh, en-us; q=0.8, fr-fr; q=0.6, fr; q=0.5", ["fr", "en"]),
    # A region of the same language
    ("en", "zh, en-us; q=0.8", ["fr", "en"]),
    ("fr_FR", "ja-JP,fr_CA;q=0.7,fr;q=0.5", ["en_US", "fr_FR"]),
    ("fr_FR", "ja-JP,fr_CA;q=0.7", ["en_US", "fr_FR"]),
    ("fr_FR", "ja-JP,fr;q=0.5", ["en_US", "fr_FR"]),
    ("fr_FR", "ja-JP,fr;q=0.5,en_US;q=0.3", ["en_US", "fr_FR"]),
    ("fr_FR", "ja-JP,fr_CA;q=0.7,ru-ru;q=0.3", ["en_US", "fr_FR"]),
    ("fr_FR", "ja-JP,fr_CA;q=0.7,en;q=0.5", ["en_US", "fr_FR"]),
    # Two exact matches, the one weighted higher wins
    ("fr_FR", "en-us;q=0.5,fr-fr", ["en_US", "fr_FR"]),
    # A script of the same language and region, either way round
    ("hi_IN", "fr-fr,hi_Latn_IN;q=0.5", ["hi_IN", "en_US"]),
    ("hi_Latn_IN", "fr-fr,hi_IN;q=0.5", ["hi_Latn_IN", "en_US"]),
    # Variants, extensions and private use do not get in the way
    ("en_US", "en-latn-us-fonapi-u-nu-numerical-x-private,fr;q=0.5", ["fr_FR", "en_US"]),
    # The script counts for more than the region
    ("zh_Hans", "zh-hans-tw, zh-hant-tw", ["zh_Hans", "zh_tw"]),
    # A language is not another one its code begins with
    ("en", "fi", ["en", "fil"]),
    ("fil", "fi, fil-ph;q=0.5", ["en", "fil"]),
]


@pytest.mark.parametrize(("expected", "accept_language", "locales"), _PREFERRED)
def test_it_picks_the_locale_that_answers_the_request_best(
    expected: str | None, accept_language: str | None, locales: list[str]
) -> None:
    assert preferred_language(_asking(accept_language), locales) == expected


def test_it_answers_in_the_first_locale_when_none_of_them_was_asked_for() -> None:
    request = _asking("fr-CH, fr;q=0.9, en;q=0.8")

    assert preferred_language(request, ["de", "it"]) == "de"


def test_it_negotiates_a_region_down_to_its_language() -> None:
    request = _asking("fr-CH, fr;q=0.9, en;q=0.8")

    assert preferred_language(request, ["en", "fr"]) == "fr"
