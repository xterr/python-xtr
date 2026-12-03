from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from xtr_translation.exception import InvalidArgumentError
from xtr_translation.provider import NullProvider, TranslationProviderCollection

if TYPE_CHECKING:
    from collections.abc import Iterator

    from xtr_translation.provider import ProviderInterface


def create_provider_collection() -> TranslationProviderCollection:
    return TranslationProviderCollection({"foo": NullProvider(), "baz": NullProvider()})


def test_keys() -> None:
    assert create_provider_collection().keys() == ["foo", "baz"]


def test_keys_with_a_generator() -> None:
    def providers() -> Iterator[tuple[str, ProviderInterface]]:
        yield "foo", NullProvider()
        yield "baz", NullProvider()

    assert TranslationProviderCollection(providers()).keys() == ["foo", "baz"]


def test_str() -> None:
    assert str(create_provider_collection()) == "[foo,baz]"


def test_has() -> None:
    assert create_provider_collection().has("foo")
    assert not create_provider_collection().has("bar")


def test_get() -> None:
    provider = NullProvider()

    collection = TranslationProviderCollection({"foo": provider, "baz": NullProvider()})

    assert collection.get("foo") is provider


def test_get_refuses_an_unknown_name() -> None:
    with pytest.raises(InvalidArgumentError) as caught:
        _ = create_provider_collection().get("invalid")

    assert str(caught.value) == 'Provider "invalid" not found. Available: "[foo,baz]".'
    assert isinstance(caught.value, ValueError)
