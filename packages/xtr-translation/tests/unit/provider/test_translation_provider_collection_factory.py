from __future__ import annotations

import pytest

from xtr_translation.exception import InvalidArgumentError, UnsupportedSchemeError
from xtr_translation.provider import (
    Dsn,
    FilteringProvider,
    NullProviderFactory,
    TranslationProviderCollectionFactory,
)


def create_factory() -> TranslationProviderCollectionFactory:
    return TranslationProviderCollectionFactory([NullProviderFactory()], ["en", "fr"])


def test_from_config_builds_one_provider_per_name() -> None:
    collection = create_factory().from_config(
        {
            "first": {"dsn": "null://null"},
            "second": {"dsn": "null://default", "locales": ["de"], "domains": ["messages"]},
        }
    )

    assert collection.keys() == ["first", "second"]
    first = collection.get("first")
    second = collection.get("second")
    assert isinstance(first, FilteringProvider)
    assert isinstance(second, FilteringProvider)
    assert str(first) == "null"
    assert first.locales == ("en", "fr")
    assert first.domains == ()
    assert second.locales == ("de",)
    assert second.domains == ("messages",)


def test_from_config_falls_back_to_the_enabled_locales_for_an_empty_list() -> None:
    collection = create_factory().from_config({"x": {"dsn": "null://null", "locales": []}})

    provider = collection.get("x")
    assert isinstance(provider, FilteringProvider)
    assert provider.locales == ("en", "fr")


def test_from_config_refuses_a_scheme_no_factory_serves() -> None:
    with pytest.raises(UnsupportedSchemeError) as caught:
        _ = create_factory().from_config({"x": {"dsn": "foo://user:s3cr3t@x"}})

    assert str(caught.value) == 'The "foo" scheme is not supported.'
    assert "s3cr3t" not in str(caught.value)


def test_from_config_refuses_an_invalid_dsn() -> None:
    with pytest.raises(InvalidArgumentError):
        _ = create_factory().from_config({"x": {"dsn": "//nowhere"}})


def test_from_dsn_object_picks_the_first_factory_that_supports_the_dsn() -> None:
    provider = create_factory().from_dsn_object(Dsn("null://null"), ["en"], ["messages"])

    assert isinstance(provider, FilteringProvider)
    assert provider.locales == ("en",)
    assert provider.domains == ("messages",)


def test_from_dsn_object_without_factories_refuses_every_scheme() -> None:
    factory = TranslationProviderCollectionFactory([], ["en"])

    with pytest.raises(UnsupportedSchemeError):
        _ = factory.from_dsn_object(Dsn("null://null"), ["en"])
