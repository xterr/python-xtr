"""A bag of catalogues, one per locale, compared with another bag."""

from __future__ import annotations

import pytest

from xtr_translation.exception import InvalidArgumentError
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.translator_bag import TranslatorBag
from xtr_translation.translator_bag_interface import TranslatorBagInterface


def _messages_of(bag: TranslatorBag) -> dict[str, dict[str, dict[str, str]]]:
    return {catalogue.get_locale(): catalogue.all() for catalogue in bag.get_catalogues()}


def _bag(*catalogues: MessageCatalogue) -> TranslatorBag:
    bag = TranslatorBag()
    for catalogue in catalogues:
        bag.add_catalogue(catalogue)
    return bag


def test_it_satisfies_the_bag_contract() -> None:
    assert isinstance(TranslatorBag(), TranslatorBagInterface)


def test_all() -> None:
    messages = {"domain1": {"foo": "foo"}, "domain2": {"bar": "bar"}}
    bag = _bag(MessageCatalogue("en", messages))

    assert _messages_of(bag) == {"en": messages}


def test_all_prefers_the_icu_messages() -> None:
    bag = _bag(
        MessageCatalogue(
            "en",
            {
                "domain1+intl-icu": {"foo": "bar"},
                "domain1": {"foo": "foo"},
                "domain2": {"bar": "bar"},
                "domain2+intl-icu": {"bar": "foo"},
                "domain3+intl-icu": {"biz": "biz"},
            },
        )
    )

    assert _messages_of(bag) == {
        "en": {
            "domain1": {"foo": "bar"},
            "domain2": {"bar": "foo"},
            "domain3": {"biz": "biz"},
        }
    }


def test_diff() -> None:
    bag_a = _bag(
        MessageCatalogue(
            "en",
            {"domain1": {"foo": "foo", "bar": "bar"}, "domain2": {"baz": "baz", "qux": "qux"}},
        )
    )
    bag_b = _bag(
        MessageCatalogue(
            "en", {"domain1": {"foo": "foo"}, "domain2": {"baz": "baz", "corge": "corge"}}
        )
    )

    assert _messages_of(bag_a.diff(bag_b)) == {
        "en": {"domain1": {"bar": "bar"}, "domain2": {"qux": "qux"}}
    }


def test_diff_with_intl_domain() -> None:
    bag_a = _bag(
        MessageCatalogue(
            "en",
            {
                "domain1+intl-icu": {"foo": "foo", "bar": "bar"},
                "domain2": {"baz": "baz", "qux": "qux"},
            },
        )
    )
    bag_b = _bag(
        MessageCatalogue(
            "en", {"domain1": {"foo": "foo"}, "domain2": {"baz": "baz", "corge": "corge"}}
        )
    )

    assert _messages_of(bag_a.diff(bag_b)) == {
        "en": {"domain1": {"bar": "bar"}, "domain2": {"qux": "qux"}}
    }


def test_diff_lists_icu_messages_under_their_bare_domain() -> None:
    bag_a = _bag(MessageCatalogue("en", {"domain1+intl-icu": {"foo": "foo", "bar": "bar"}}))
    bag_b = _bag(MessageCatalogue("en", {"domain1": {"foo": "foo"}}))

    catalogue = bag_a.diff(bag_b).get_catalogue("en")

    assert catalogue.all("domain1+intl-icu") == {}
    assert catalogue.all("domain1") == {"bar": "bar"}


def test_diff_against_a_bag_lacking_the_locale_keeps_the_whole_catalogue() -> None:
    bag_a = _bag(MessageCatalogue("fr", {"messages": {"a": "a"}}))

    assert _messages_of(bag_a.diff(TranslatorBag())) == {"fr": {"messages": {"a": "a"}}}


def test_intersect() -> None:
    bag_a = _bag(
        MessageCatalogue(
            "en",
            {"domain1": {"foo": "foo", "bar": "bar"}, "domain2": {"baz": "baz", "qux": "qux"}},
        )
    )
    bag_b = _bag(
        MessageCatalogue(
            "en",
            {"domain1": {"foo": "foo", "baz": "baz"}, "domain2": {"baz": "baz", "corge": "corge"}},
        )
    )

    assert _messages_of(bag_a.intersect(bag_b)) == {
        "en": {"domain1": {"foo": "foo"}, "domain2": {"baz": "baz"}}
    }


def test_intersect_against_a_bag_lacking_the_locale_holds_an_empty_catalogue() -> None:
    bag_a = _bag(MessageCatalogue("fr", {"messages": {"a": "a"}}))

    assert _messages_of(bag_a.intersect(TranslatorBag())) == {"fr": {}}


def test_get_catalogue_hands_out_an_empty_catalogue_for_an_unknown_locale() -> None:
    bag = TranslatorBag()

    catalogue = bag.get_catalogue("de")

    assert catalogue.get_locale() == "de"
    assert catalogue.all() == {}
    assert bag.get_catalogues() == [catalogue]


def test_get_catalogue_without_a_locale_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="no default locale"):
        _ = TranslatorBag().get_catalogue()


def test_adding_a_catalogue_of_a_known_locale_keeps_the_messages_already_there() -> None:
    first = MessageCatalogue("en", {"messages": {"a": "first_a"}})
    second = MessageCatalogue("en", {"messages": {"a": "second_a", "b": "second_b"}})
    bag = _bag(first, second)

    assert bag.get_catalogue("en") is second
    assert second.all("messages") == {"a": "first_a", "b": "second_b"}


def test_add_bag_adds_every_catalogue_of_the_other_bag() -> None:
    bag = _bag(MessageCatalogue("en", {"messages": {"a": "a"}}))

    bag.add_bag(
        _bag(
            MessageCatalogue("en", {"messages": {"b": "b"}}),
            MessageCatalogue("fr", {"messages": {"c": "c"}}),
        )
    )

    assert _messages_of(bag) == {
        "en": {"messages": {"a": "a", "b": "b"}},
        "fr": {"messages": {"c": "c"}},
    }
