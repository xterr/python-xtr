"""Reading the local translation files for the push, pull and source-update commands."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from tests.support.translation_files import write_xliff
from xtr_translation.command._translation_helpers import (
    filter_catalogue,
    read_local_translations,
)
from xtr_translation.loader import XliffFileLoader
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.reader import TranslationReader

if TYPE_CHECKING:
    from xtr_translation.translator_bag import TranslatorBag


def _catalogue() -> MessageCatalogue:
    catalogue = MessageCatalogue(
        "en",
        {
            "messages": {"plain": "P", "both": "plain text"},
            "messages+intl-icu": {"icu": "{n}", "both": "icu text"},
            "other": {"o": "O"},
        },
    )
    catalogue.set_metadata("plain", {"source": "p"})
    catalogue.set_metadata("icu", {"source": "i"}, "messages+intl-icu")
    catalogue.set_metadata("o", {"source": "o"}, "other")
    catalogue.add_resource(Path("messages.en.xlf"))
    return catalogue


def test_filter_catalogue_keeps_the_domain_with_its_icu_messages_apart() -> None:
    filtered = filter_catalogue(_catalogue(), "messages")

    assert filtered.get_locale() == "en"
    assert filtered.all("messages+intl-icu") == {"icu": "{n}", "both": "icu text"}
    assert filtered.all() == {"messages": {"icu": "{n}", "both": "icu text", "plain": "P"}}


def test_filter_catalogue_keeps_the_metadata_of_the_domain_only() -> None:
    filtered = filter_catalogue(_catalogue(), "messages")

    assert filtered.get_metadata("", "") == {
        "messages+intl-icu": {"icu": {"source": "i"}},
        "messages": {"plain": {"source": "p"}},
    }


def test_filter_catalogue_keeps_the_resources() -> None:
    assert filter_catalogue(_catalogue(), "other").get_resources() == [Path("messages.en.xlf")]


def test_filter_catalogue_of_a_missing_domain_is_empty() -> None:
    assert filter_catalogue(_catalogue(), "missing").all() == {}


def _read(tmp_path: Path, locales: list[str], domains: list[str]) -> TranslatorBag:
    reader = TranslationReader()
    reader.add_loader("xlf", XliffFileLoader())
    return read_local_translations(reader, locales, domains, [str(tmp_path)])


def test_read_local_translations_reads_every_domain_when_none_is_named(tmp_path: Path) -> None:
    _ = write_xliff(tmp_path, {"a": "A"})
    _ = write_xliff(tmp_path, {"b": "B"}, "en", "other.%locale%.xlf")

    bag = _read(tmp_path, ["en"], [])

    assert bag.get_catalogue("en").all() == {"messages": {"a": "A"}, "other": {"b": "B"}}


def test_read_local_translations_keeps_only_the_domains_named(tmp_path: Path) -> None:
    _ = write_xliff(tmp_path, {"a": "A"})
    _ = write_xliff(tmp_path, {"b": "B"}, "en", "other.%locale%.xlf")
    _ = write_xliff(tmp_path, {"c": "C"}, "en", "third.%locale%.xlf")

    bag = _read(tmp_path, ["en"], ["other", "third"])

    assert bag.get_catalogue("en").all() == {"other": {"b": "B"}, "third": {"c": "C"}}


def test_read_local_translations_holds_a_catalogue_per_locale(tmp_path: Path) -> None:
    _ = write_xliff(tmp_path, {"a": "A"}, "fr")

    bag = _read(tmp_path, ["en", "fr"], [])

    assert [catalogue.get_locale() for catalogue in bag.get_catalogues()] == ["en", "fr"]
    assert bag.get_catalogue("fr").all() == {"messages": {"a": "A"}}
