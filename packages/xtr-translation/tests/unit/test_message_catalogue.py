from __future__ import annotations

from pathlib import Path

import pytest

from xtr_translation.catalogue_metadata_aware_interface import CatalogueMetadataAwareInterface
from xtr_translation.exception import LogicError
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.message_catalogue_interface import MessageCatalogueInterface
from xtr_translation.metadata_aware_interface import MetadataAwareInterface


def test_it_satisfies_every_interface_it_implements() -> None:
    catalogue = MessageCatalogue("en")

    assert isinstance(catalogue, MessageCatalogueInterface)
    assert isinstance(catalogue, MetadataAwareInterface)
    assert isinstance(catalogue, CatalogueMetadataAwareInterface)


def test_get_locale() -> None:
    assert MessageCatalogue("en").get_locale() == "en"


def test_get_domains_strips_the_icu_suffix_and_lists_each_domain_once() -> None:
    catalogue = MessageCatalogue(
        "en", {"domain1": {}, "domain2": {}, "domain2+intl-icu": {}, "domain3+intl-icu": {}}
    )

    assert catalogue.get_domains() == ["domain1", "domain2", "domain3"]


def test_all() -> None:
    messages = {"domain1": {"foo": "foo"}, "domain2": {"bar": "bar"}}
    catalogue = MessageCatalogue("en", messages)

    assert catalogue.all("domain1") == {"foo": "foo"}
    assert catalogue.all("domain88") == {}
    assert catalogue.all() == messages


def test_all_prefers_the_icu_messages_of_a_domain() -> None:
    catalogue = MessageCatalogue(
        "en",
        {
            "domain1+intl-icu": {"foo": "bar"},
            "domain1": {"foo": "foo"},
            "domain2": {"bar": "bar"},
            "domain2+intl-icu": {"bar": "foo"},
            "domain3+intl-icu": {"biz": "biz"},
        },
    )

    assert catalogue.all("domain1") == {"foo": "bar"}
    assert catalogue.all("domain2") == {"bar": "foo"}
    assert catalogue.all("domain3") == {"biz": "biz"}
    assert catalogue.all() == {
        "domain1": {"foo": "bar"},
        "domain2": {"bar": "foo"},
        "domain3": {"biz": "biz"},
    }


def test_all_intl_icu() -> None:
    catalogue = MessageCatalogue(
        "en",
        {
            "domain1+intl-icu": {"foo": "bar"},
            "domain2+intl-icu": {"bar": "foo"},
            "domain2": {"biz": "biz"},
        },
    )

    # An icu domain asked for by name is returned on its own.
    assert catalogue.all("domain1+intl-icu") == {"foo": "bar"}
    assert catalogue.all("domain2+intl-icu") == {"bar": "foo"}
    # A plain domain merges both buckets, icu messages first.
    assert list(catalogue.all("domain2").items()) == [("bar", "foo"), ("biz", "biz")]
    everything = catalogue.all()
    assert list(everything) == ["domain1", "domain2"]
    assert list(everything["domain1"].items()) == [("foo", "bar")]
    assert list(everything["domain2"].items()) == [("bar", "foo"), ("biz", "biz")]


def test_has() -> None:
    catalogue = MessageCatalogue(
        "en", {"domain1": {"foo": "foo"}, "domain2+intl-icu": {"bar": "bar"}}
    )

    assert catalogue.has("foo", "domain1")
    assert catalogue.has("bar", "domain2")
    assert not catalogue.has("bar", "domain1")
    assert not catalogue.has("foo", "domain88")


def test_has_looks_into_the_fallback_but_defines_does_not() -> None:
    catalogue = MessageCatalogue("fr")
    catalogue.add_fallback_catalogue(MessageCatalogue("en", {"messages": {"x": "X"}}))

    assert catalogue.has("x")
    assert not catalogue.defines("x")


def test_defines_sees_both_buckets() -> None:
    catalogue = MessageCatalogue(
        "en", {"domain1": {"foo": "foo"}, "domain2+intl-icu": {"bar": "bar"}}
    )

    assert catalogue.defines("foo", "domain1")
    assert catalogue.defines("bar", "domain2")
    assert not catalogue.defines("bar", "domain1")


def test_get_set() -> None:
    catalogue = MessageCatalogue(
        "en",
        {
            "domain1": {"foo": "foo"},
            "domain2": {"bar": "bar"},
            "domain2+intl-icu": {"bar": "foo"},
        },
    )
    catalogue.set("foo1", "foo1", "domain1")

    assert catalogue.get("foo", "domain1") == "foo"
    assert catalogue.get("foo1", "domain1") == "foo1"
    assert catalogue.get("bar", "domain2") == "foo"


def test_get_returns_the_id_when_nothing_translates_it() -> None:
    assert MessageCatalogue("en").get("missing") == "missing"


def test_get_walks_the_fallback_chain() -> None:
    catalogue = MessageCatalogue("fr")
    catalogue.add_fallback_catalogue(MessageCatalogue("en", {"messages": {"x": "en text"}}))

    assert catalogue.get("x") == "en text"


def test_add() -> None:
    catalogue = MessageCatalogue("en", {"domain1": {"foo": "foo"}, "domain2": {"bar": "bar"}})
    catalogue.add({"foo1": "foo1"}, "domain1")

    assert catalogue.get("foo", "domain1") == "foo"
    assert catalogue.get("foo1", "domain1") == "foo1"

    catalogue.add({"foo": "bar"}, "domain1")
    assert catalogue.get("foo", "domain1") == "bar"
    assert catalogue.get("foo1", "domain1") == "foo1"

    catalogue.add({"foo": "bar"}, "domain88")
    assert catalogue.get("foo", "domain88") == "bar"


def test_add_intl_icu() -> None:
    catalogue = MessageCatalogue("en", {"domain1+intl-icu": {"foo": "foo"}})
    catalogue.add({"foo1": "foo1"}, "domain1")
    catalogue.add({"foo": "bar"}, "domain1")

    assert catalogue.get("foo", "domain1") == "bar"
    assert catalogue.get("foo1", "domain1") == "foo1"


def test_add_drops_an_icu_bucket_it_emptied() -> None:
    catalogue = MessageCatalogue("en", {"domain1+intl-icu": {"foo": "foo"}})
    catalogue.add({"foo": "bar"}, "domain1")

    assert catalogue.all("domain1+intl-icu") == {}
    assert catalogue.all() == {"domain1": {"foo": "bar"}}


def test_add_to_the_icu_bucket_removes_the_id_from_the_plain_one() -> None:
    catalogue = MessageCatalogue("en", {"domain1": {"foo": "foo", "keep": "keep"}})
    catalogue.add({"foo": "{n}"}, "domain1+intl-icu")

    assert catalogue.all("domain1+intl-icu") == {"foo": "{n}"}
    assert catalogue.get("foo", "domain1") == "{n}"
    assert catalogue.get("keep", "domain1") == "keep"


def test_replace() -> None:
    catalogue = MessageCatalogue(
        "en", {"domain1": {"foo": "foo"}, "domain1+intl-icu": {"bar": "bar"}}
    )
    catalogue.replace({"foo1": "foo1"}, "domain1")

    assert catalogue.all("domain1") == {"foo1": "foo1"}


def test_the_messages_it_was_built_with_are_copied() -> None:
    messages = {"domain1": {"foo": "foo"}}
    catalogue = MessageCatalogue("en", messages)
    catalogue.add({"bar": "bar"}, "domain1")

    assert messages == {"domain1": {"foo": "foo"}}


def test_add_catalogue() -> None:
    r = Path("r")
    r1 = Path("r1")
    catalogue = MessageCatalogue("en", {"domain1": {"foo": "foo"}})
    catalogue.add_resource(r)
    catalogue1 = MessageCatalogue(
        "en", {"domain1": {"foo1": "foo1"}, "domain2+intl-icu": {"bar": "bar"}}
    )
    catalogue1.add_resource(r1)

    catalogue.add_catalogue(catalogue1)

    assert catalogue.get("foo", "domain1") == "foo"
    assert catalogue.get("foo1", "domain1") == "foo1"
    assert catalogue.get("bar", "domain2") == "bar"
    assert catalogue.get("bar", "domain2+intl-icu") == "bar"
    assert catalogue.get_resources() == [r, r1]


def test_add_fallback_catalogue() -> None:
    r = Path("r")
    r1 = Path("r1")
    r2 = Path("r2")
    catalogue = MessageCatalogue("fr_FR", {"domain1": {"foo": "foo"}, "domain2": {"bar": "bar"}})
    catalogue.add_resource(r)
    catalogue1 = MessageCatalogue("fr", {"domain1": {"foo": "bar", "foo1": "foo1"}})
    catalogue1.add_resource(r1)
    catalogue2 = MessageCatalogue("en")
    catalogue2.add_resource(r2)

    catalogue.add_fallback_catalogue(catalogue1)
    catalogue1.add_fallback_catalogue(catalogue2)

    assert catalogue.get("foo", "domain1") == "foo"
    assert catalogue.get("foo1", "domain1") == "foo1"
    assert catalogue.get_resources() == [r, r1, r2]
    assert catalogue.get_fallback_catalogue() is catalogue1


def test_add_fallback_catalogue_with_parent_circular_reference() -> None:
    main = MessageCatalogue("en_US")
    fallback = MessageCatalogue("fr_FR")
    fallback.add_fallback_catalogue(main)

    with pytest.raises(LogicError, match='fallback catalogue for locale "fr_FR"'):
        main.add_fallback_catalogue(fallback)


def test_add_fallback_catalogue_with_fallback_circular_reference() -> None:
    fr = MessageCatalogue("fr")
    en = MessageCatalogue("en")
    es = MessageCatalogue("es")
    fr.add_fallback_catalogue(en)
    es.add_fallback_catalogue(en)

    with pytest.raises(LogicError, match="Circular reference"):
        en.add_fallback_catalogue(fr)


def test_a_catalogue_cannot_fall_back_on_its_own_locale() -> None:
    catalogue = MessageCatalogue("en")

    with pytest.raises(LogicError, match="Circular reference"):
        catalogue.add_fallback_catalogue(MessageCatalogue("en"))


def test_a_cycle_further_down_the_fallback_chain_is_refused() -> None:
    fr = MessageCatalogue("fr")
    en = MessageCatalogue("en")
    en.add_fallback_catalogue(MessageCatalogue("de"))
    fr.add_fallback_catalogue(en)
    catalogue = MessageCatalogue("de")

    with pytest.raises(LogicError, match='locale "fr"'):
        catalogue.add_fallback_catalogue(fr)


def test_falling_back_on_the_locale_of_a_catalogue_further_up_is_refused_untouched() -> None:
    fr_fr = MessageCatalogue("fr_FR")
    fr = MessageCatalogue("fr")
    fr_fr.add_fallback_catalogue(fr)
    other = MessageCatalogue("fr_FR")
    other.add_resource(Path("messages.fr_FR.yaml"))

    with pytest.raises(LogicError, match='locale "fr_FR"'):
        fr.add_fallback_catalogue(other)

    assert fr.get_resources() == []
    assert fr.get_fallback_catalogue() is None


def test_add_catalogue_when_locale_is_not_the_same_as_the_current_one() -> None:
    catalogue = MessageCatalogue("en")

    with pytest.raises(LogicError, match=r'locale "fr" as the current locale .* is "en"'):
        catalogue.add_catalogue(MessageCatalogue("fr", {}))


def test_get_add_resource() -> None:
    catalogue = MessageCatalogue("en")
    r = Path("r")
    catalogue.add_resource(r)
    catalogue.add_resource(Path("r"))
    r1 = Path("r1")
    catalogue.add_resource(r1)

    assert catalogue.get_resources() == [r, r1]


def test_a_catalogue_with_only_files_behind_it_is_cacheable() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add_resource(Path("messages.en.yaml"))

    assert catalogue.is_cacheable()


def test_a_resource_read_from_no_file_makes_it_uncacheable_and_lists_no_path() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add_resource(Path("messages.en.yaml"))
    catalogue.add_resource(None)

    assert not catalogue.is_cacheable()
    assert catalogue.get_resources() == [Path("messages.en.yaml")]


def test_adding_an_uncacheable_catalogue_makes_it_uncacheable() -> None:
    catalogue = MessageCatalogue("en")
    other = MessageCatalogue("en")
    other.add_resource(None)

    catalogue.add_catalogue(other)

    assert not catalogue.is_cacheable()


def test_an_uncacheable_fallback_makes_the_whole_chain_uncacheable() -> None:
    fr_fr = MessageCatalogue("fr_FR")
    fr = MessageCatalogue("fr")
    fr_fr.add_fallback_catalogue(fr)
    en = MessageCatalogue("en")
    en.add_resource(None)

    fr.add_fallback_catalogue(en)

    assert not fr.is_cacheable()
    assert not fr_fr.is_cacheable()


def test_metadata_delete() -> None:
    catalogue = MessageCatalogue("en")

    assert catalogue.get_metadata("", "") == {}
    catalogue.delete_metadata("key", "messages")
    catalogue.delete_metadata("", "messages")
    catalogue.delete_metadata()
    assert catalogue.get_metadata("", "") == {}


def test_metadata_set_get_delete() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.set_metadata("key", "value")
    assert catalogue.get_metadata("key", "messages") == "value"

    catalogue.set_metadata("key2", [])
    assert catalogue.get_metadata("key2", "messages") == []

    catalogue.delete_metadata("key2", "messages")
    assert catalogue.get_metadata("key2", "messages") is None

    catalogue.delete_metadata("key2", "domain")
    assert catalogue.get_metadata("key2", "domain") is None


def test_metadata_with_an_empty_key_is_the_whole_domain() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.set_metadata("a", 1)
    catalogue.set_metadata("b", 2)

    assert catalogue.get_metadata() == {"a": 1, "b": 2}

    catalogue.delete_metadata()
    assert catalogue.get_metadata("", "") == {}


def test_metadata_prefers_the_icu_domain_and_falls_back_to_the_plain_one() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.set_metadata("shared", "icu", "messages+intl-icu")
    catalogue.set_metadata("shared", "plain")
    catalogue.set_metadata("plain_only", "plain")

    assert catalogue.get_metadata("shared") == "icu"
    assert catalogue.get_metadata("plain_only") == "plain"
    assert catalogue.get_metadata() == {"shared": "icu"}


def test_delete_metadata_with_an_empty_key_drops_the_domain() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.set_metadata("a", 1, "one")
    catalogue.set_metadata("a", 1, "two")

    catalogue.delete_metadata("", "one")

    assert catalogue.get_metadata("", "") == {"two": {"a": 1}}


def test_catalogue_metadata_with_zero_key() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.set_catalogue_metadata("0", "zero")
    catalogue.set_catalogue_metadata("other", "value")

    assert catalogue.get_catalogue_metadata("0") == "zero"
    assert catalogue.get_catalogue_metadata() == {"0": "zero", "other": "value"}

    catalogue.delete_catalogue_metadata("0")

    assert catalogue.get_catalogue_metadata("0") is None
    assert catalogue.get_catalogue_metadata("other") == "value"


def test_catalogue_metadata_with_zero_domain() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.set_catalogue_metadata("key", "zero domain", "0")
    catalogue.set_catalogue_metadata("other", "keep", "0")
    catalogue.set_catalogue_metadata("key", "default domain")

    assert catalogue.get_catalogue_metadata("key", "0") == "zero domain"
    assert catalogue.get_catalogue_metadata("", "0") == {"key": "zero domain", "other": "keep"}

    catalogue.delete_catalogue_metadata("key", "0")

    assert catalogue.get_catalogue_metadata("key", "0") is None
    assert catalogue.get_catalogue_metadata("other", "0") == "keep"
    assert catalogue.get_catalogue_metadata("key") == "default domain"

    catalogue.delete_catalogue_metadata("", "0")

    assert catalogue.get_catalogue_metadata("", "") == {"messages": {"key": "default domain"}}

    catalogue.delete_catalogue_metadata("", "")

    assert catalogue.get_catalogue_metadata("", "") == {}


def test_metadata_merge() -> None:
    cat1 = MessageCatalogue("en")
    cat1.set_metadata("a", "b")
    assert cat1.get_metadata("", "") == {"messages": {"a": "b"}}

    cat2 = MessageCatalogue("en")
    cat2.set_metadata("b", "c", "domain")
    assert cat2.get_metadata("", "") == {"domain": {"b": "c"}}

    cat1.add_catalogue(cat2)
    assert cat1.get_metadata("", "") == {"messages": {"a": "b"}, "domain": {"b": "c"}}


def test_catalogue_metadata_merge() -> None:
    cat1 = MessageCatalogue("en")
    cat1.set_catalogue_metadata("a", "b")
    cat2 = MessageCatalogue("en")
    cat2.set_catalogue_metadata("b", "c", "domain")

    cat1.add_catalogue(cat2)

    assert cat1.get_catalogue_metadata("", "") == {
        "messages": {"a": "b"},
        "domain": {"b": "c"},
    }


def test_the_metadata_it_hands_out_is_a_copy() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.set_metadata("a", "b")
    catalogue.set_catalogue_metadata("a", "b")

    everything = catalogue.get_metadata("", "")
    catalogue_everything = catalogue.get_catalogue_metadata("", "")
    assert isinstance(everything, dict)
    assert isinstance(catalogue_everything, dict)
    everything.clear()
    catalogue_everything.clear()

    assert catalogue.get_metadata("a") == "b"
    assert catalogue.get_catalogue_metadata("a") == "b"
