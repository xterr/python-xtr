from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest

from xtr_translation.provider import FilteringProvider, NullProvider, ProviderInterface
from xtr_translation.translator_bag import TranslatorBag

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_translation.translator_bag_interface import TranslatorBagInterface

pytestmark = pytest.mark.anyio


@final
class RecordingProvider(ProviderInterface):
    """Remembers what it was asked, and answers with the bag it was given."""

    def __init__(self) -> None:
        self.bag = TranslatorBag()
        self.reads: list[tuple[list[str], list[str]]] = []
        self.written: list[TranslatorBagInterface] = []
        self.deleted: list[TranslatorBagInterface] = []

    @override
    def __str__(self) -> str:
        return "recording://default"

    @override
    async def write(self, translator_bag: TranslatorBagInterface) -> None:
        self.written.append(translator_bag)

    @override
    async def read(self, domains: Sequence[str], locales: Sequence[str]) -> TranslatorBag:
        self.reads.append((list(domains), list(locales)))
        return self.bag

    @override
    async def delete(self, translator_bag: TranslatorBagInterface) -> None:
        self.deleted.append(translator_bag)


def test_it_is_named_after_the_provider_it_wraps() -> None:
    assert str(FilteringProvider(RecordingProvider(), ["en"])) == "recording://default"


def test_it_is_a_provider() -> None:
    assert isinstance(FilteringProvider(NullProvider(), ["en"]), ProviderInterface)


async def test_read_asks_only_for_the_locales_it_is_configured_with() -> None:
    inner = RecordingProvider()
    provider = FilteringProvider(inner, ["en", "fr", "de"])

    bag = await provider.read(["messages", "validators"], ["de", "it", "en"])

    assert bag is inner.bag
    assert inner.reads == [(["messages", "validators"], ["en", "de"])]


async def test_read_asks_only_for_the_domains_it_is_configured_with() -> None:
    inner = RecordingProvider()
    provider = FilteringProvider(inner, ["en"], ["security", "messages"])

    _ = await provider.read(["messages", "validators", "security"], ["en"])

    assert inner.reads == [(["security", "messages"], ["en"])]


async def test_write_and_delete_go_to_the_provider_unfiltered() -> None:
    inner = RecordingProvider()
    provider = FilteringProvider(inner, ["en"], ["messages"])
    bag = TranslatorBag()

    await provider.write(bag)
    await provider.delete(bag)

    assert inner.written == [bag]
    assert inner.deleted == [bag]


def test_it_exposes_its_domains() -> None:
    assert FilteringProvider(NullProvider(), ["en"]).domains == ()
    assert FilteringProvider(NullProvider(), ["en"], ["messages"]).domains == ("messages",)
