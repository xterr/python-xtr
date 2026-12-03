"""The merge keeps every message of both catalogues, the source's winning."""

from __future__ import annotations

from tests.support.catalogue_state import catalogue_state
from xtr_translation.catalogue import MergeOperation
from xtr_translation.message_catalogue import MessageCatalogue


def test_get_messages_from_single_domain() -> None:
    operation = MergeOperation(
        MessageCatalogue("en", {"messages": {"a": "old_a", "b": "old_b"}}),
        MessageCatalogue("en", {"messages": {"a": "new_a", "c": "new_c"}}),
    )

    assert operation.get_messages("messages") == {"a": "old_a", "b": "old_b", "c": "new_c"}
    assert operation.get_new_messages("messages") == {"c": "new_c"}
    assert operation.get_obsolete_messages("messages") == {}


def test_get_result_from_single_domain() -> None:
    operation = MergeOperation(
        MessageCatalogue("en", {"messages": {"a": "old_a", "b": "old_b"}}),
        MessageCatalogue("en", {"messages": {"a": "new_a", "c": "new_c"}}),
    )

    assert catalogue_state(operation.get_result()) == catalogue_state(
        MessageCatalogue("en", {"messages": {"a": "old_a", "b": "old_b", "c": "new_c"}})
    )


def test_get_result_from_intl_domain() -> None:
    operation = MergeOperation(
        MessageCatalogue(
            "en",
            {"messages": {"a": "old_a", "b": "old_b"}, "messages+intl-icu": {"d": "old_d"}},
        ),
        MessageCatalogue("en", {"messages+intl-icu": {"a": "new_a", "c": "new_c"}}),
    )

    assert catalogue_state(operation.get_result()) == catalogue_state(
        MessageCatalogue(
            "en",
            {
                "messages": {"b": "old_b"},
                "messages+intl-icu": {"d": "old_d", "c": "new_c", "a": "new_a"},
            },
        )
    )


def test_get_result_with_metadata() -> None:
    left = MessageCatalogue("en", {"messages": {"a": "old_a", "b": "old_b"}})
    left.set_metadata("a", "foo", "messages")
    left.set_metadata("b", "bar", "messages")
    right = MessageCatalogue("en", {"messages": {"b": "new_b", "c": "new_c"}})
    right.set_metadata("b", "baz", "messages")
    right.set_metadata("c", "qux", "messages")
    merged = MessageCatalogue("en", {"messages": {"a": "old_a", "b": "old_b", "c": "new_c"}})
    merged.set_metadata("a", "foo", "messages")
    merged.set_metadata("b", "bar", "messages")
    merged.set_metadata("c", "qux", "messages")

    result = MergeOperation(left, right).get_result()

    assert catalogue_state(result) == catalogue_state(merged)


def test_get_result_with_metadata_from_intl_domain() -> None:
    left = MessageCatalogue("en", {"messages+intl-icu": {"a": "old_a", "b": "old_b"}})
    left.set_metadata("a", "foo", "messages+intl-icu")
    left.set_metadata("b", "bar", "messages+intl-icu")
    right = MessageCatalogue("en", {"messages+intl-icu": {"b": "new_b", "c": "new_c"}})
    right.set_metadata("b", "baz", "messages+intl-icu")
    right.set_metadata("c", "qux", "messages+intl-icu")
    merged = MessageCatalogue(
        "en", {"messages+intl-icu": {"a": "old_a", "b": "old_b", "c": "new_c"}}
    )
    merged.set_metadata("a", "foo", "messages+intl-icu")
    merged.set_metadata("b", "bar", "messages+intl-icu")
    merged.set_metadata("c", "qux", "messages+intl-icu")

    result = MergeOperation(left, right).get_result()

    assert catalogue_state(result) == catalogue_state(merged)


def test_the_target_catalogue_metadata_is_kept_unless_the_result_has_it() -> None:
    source = MessageCatalogue("en", {"messages": {"a": "a"}})
    target = MessageCatalogue("en", {"messages+intl-icu": {"b": "b"}})
    target.set_catalogue_metadata("origin", "target")
    target.set_catalogue_metadata("format", "icu", "messages+intl-icu")

    result = MergeOperation(source, target).get_result()

    assert result.get_catalogue_metadata("", "") == {
        "messages": {"origin": "target"},
        "messages+intl-icu": {"format": "icu"},
    }


def test_a_message_without_metadata_takes_none_from_the_other_side() -> None:
    source = MessageCatalogue("en", {"messages": {"a": "old_a"}})
    target = MessageCatalogue("en", {"messages": {"a": "new_a", "b": "new_b"}})
    target.set_metadata("a", "from target", "messages")

    result = MergeOperation(source, target).get_result()

    assert result.get_metadata("a", "messages") is None
