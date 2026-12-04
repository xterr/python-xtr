from __future__ import annotations

import pytest

from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.provider import NullProvider, ProviderInterface
from xtr_translation.translator_bag import TranslatorBag

pytestmark = pytest.mark.anyio


def test_it_is_named_null() -> None:
    assert str(NullProvider()) == "null"


def test_it_is_a_provider() -> None:
    assert isinstance(NullProvider(), ProviderInterface)


async def test_read_returns_an_empty_bag() -> None:
    bag = await NullProvider().read(["messages"], ["en", "fr"])

    assert isinstance(bag, TranslatorBag)
    assert bag.get_catalogues() == []


async def test_write_and_delete_keep_nothing() -> None:
    provider = NullProvider()
    bag = TranslatorBag()
    bag.add_catalogue(MessageCatalogue("en", {"messages": {"a": "A"}}))

    await provider.write(bag)
    await provider.delete(bag)

    assert (await provider.read(["messages"], ["en"])).get_catalogues() == []
