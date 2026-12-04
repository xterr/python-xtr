"""The in-memory provider keeps what it is written, and its factory passes the factory suite."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import pytest

from tests.support.in_memory_provider import InMemoryProvider
from tests.support.in_memory_provider_factory import InMemoryProviderFactory
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.testing import AbstractProviderFactoryTestCase
from xtr_translation.translator_bag import TranslatorBag

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from xtr_translation.provider import ProviderFactoryInterface

pytestmark = pytest.mark.anyio


class TestInMemoryProviderFactory(AbstractProviderFactoryTestCase):
    """The provider-factory suite, run against the in-memory provider's factory."""

    __test__: ClassVar[bool] = True

    @override
    def create_factory(self) -> ProviderFactoryInterface:
        return InMemoryProviderFactory()

    @classmethod
    @override
    def supports_cases(cls) -> Iterable[tuple[bool, str]]:
        return [(True, "memory://default"), (False, "null://null")]

    @classmethod
    @override
    def create_cases(cls) -> Iterable[tuple[str, str]]:
        return [("memory://default", "memory://default"), ("memory://docs", "memory://docs")]

    @classmethod
    @override
    def unsupported_scheme_cases(cls) -> Iterable[tuple[str, str | None]]:
        return [("null://null", 'The "null" scheme is not supported')]


def _bag(locale: str, messages: Mapping[str, Mapping[str, str]]) -> TranslatorBag:
    bag = TranslatorBag()
    bag.add_catalogue(MessageCatalogue(locale, messages))
    return bag


async def test_a_read_returns_what_was_written() -> None:
    provider = InMemoryProvider()

    await provider.write(_bag("en", {"messages": {"a": "A"}, "messages+intl-icu": {"b": "{n}"}}))
    read = await provider.read(["messages"], ["en"])

    assert read.get_catalogue("en").all("messages+intl-icu") == {"b": "{n}"}
    assert read.get_catalogue("en").all("messages") == {"b": "{n}", "a": "A"}


async def test_a_read_keeps_only_the_domains_and_locales_asked_for() -> None:
    provider = InMemoryProvider()
    provider.messages = {"en": {"messages": {"a": "A"}, "other": {"o": "O"}}, "fr": {}}

    read = await provider.read(["other"], ["en"])

    assert [catalogue.all() for catalogue in read.get_catalogues()] == [{"other": {"o": "O"}}]


async def test_a_read_of_a_locale_it_lacks_gives_an_empty_catalogue() -> None:
    read = await InMemoryProvider().read(["messages"], ["de"])

    assert read.get_catalogue("de").all() == {}


async def test_a_write_replaces_the_texts_it_brings_and_keeps_the_others() -> None:
    provider = InMemoryProvider()
    provider.messages = {"en": {"messages": {"a": "old", "kept": "K"}}}

    await provider.write(_bag("en", {"messages": {"a": "new"}}))

    assert provider.messages == {"en": {"messages": {"a": "new", "kept": "K"}}}


async def test_a_write_moves_a_message_between_its_plain_and_icu_domains() -> None:
    provider = InMemoryProvider()
    provider.messages = {"en": {"messages": {"a": "A"}}}

    await provider.write(_bag("en", {"messages+intl-icu": {"a": "{n}"}}))

    assert provider.messages == {"en": {"messages": {}, "messages+intl-icu": {"a": "{n}"}}}


async def test_a_delete_removes_the_messages_it_names_from_either_domain() -> None:
    provider = InMemoryProvider()
    provider.messages = {
        "en": {"messages": {"a": "A", "kept": "K"}, "messages+intl-icu": {"b": "B"}}
    }

    await provider.delete(_bag("en", {"messages": {"a": "", "b": ""}}))

    assert provider.messages == {"en": {"messages": {"kept": "K"}, "messages+intl-icu": {}}}


def test_it_names_itself_by_its_scheme_and_name() -> None:
    assert str(InMemoryProvider("docs")) == "memory://docs"
