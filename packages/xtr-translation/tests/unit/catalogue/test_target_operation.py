"""The target operation keeps the target's messages, with the source's text where both have one."""

from __future__ import annotations

from tests.support.catalogue_state import catalogue_state
from xtr_translation.catalogue import TargetOperation
from xtr_translation.message_catalogue import MessageCatalogue


def test_get_messages_from_single_domain() -> None:
    operation = TargetOperation(
        MessageCatalogue("en", {"messages": {"a": "old_a", "b": "old_b"}}),
        MessageCatalogue("en", {"messages": {"a": "new_a", "c": "new_c"}}),
    )

    assert operation.get_messages("messages") == {"a": "old_a", "c": "new_c"}
    assert operation.get_new_messages("messages") == {"c": "new_c"}
    assert operation.get_obsolete_messages("messages") == {"b": "old_b"}


def test_get_result_from_single_domain() -> None:
    operation = TargetOperation(
        MessageCatalogue("en", {"messages": {"a": "old_a", "b": "old_b"}}),
        MessageCatalogue("en", {"messages": {"a": "new_a", "c": "new_c"}}),
    )

    assert catalogue_state(operation.get_result()) == catalogue_state(
        MessageCatalogue("en", {"messages": {"a": "old_a", "c": "new_c"}})
    )


def test_get_result_from_intl_domain() -> None:
    operation = TargetOperation(
        MessageCatalogue("en", {"messages": {"a": "old_a"}, "messages+intl-icu": {"b": "old_b"}}),
        MessageCatalogue("en", {"messages": {"a": "new_a"}, "messages+intl-icu": {"c": "new_c"}}),
    )

    assert catalogue_state(operation.get_result()) == catalogue_state(
        MessageCatalogue("en", {"messages": {"a": "old_a"}, "messages+intl-icu": {"c": "new_c"}})
    )


def test_a_message_the_target_writes_in_icu_keeps_the_source_text_in_icu() -> None:
    operation = TargetOperation(
        MessageCatalogue("en", {"messages": {"a": "old_a"}}),
        MessageCatalogue("en", {"messages+intl-icu": {"a": "new_a"}}),
    )

    assert catalogue_state(operation.get_result()) == catalogue_state(
        MessageCatalogue("en", {"messages+intl-icu": {"a": "new_a"}})
    )


def test_a_message_the_source_writes_in_icu_stays_icu() -> None:
    operation = TargetOperation(
        MessageCatalogue("en", {"messages+intl-icu": {"a": "old_a"}}),
        MessageCatalogue("en", {"messages": {"a": "new_a"}}),
    )

    assert catalogue_state(operation.get_result()) == catalogue_state(
        MessageCatalogue("en", {"messages+intl-icu": {"a": "old_a"}})
    )


def test_a_new_plain_message_beside_an_icu_one_stays_plain() -> None:
    operation = TargetOperation(
        MessageCatalogue("en", {"messages+intl-icu": {"a": "old_a"}}),
        MessageCatalogue("en", {"messages": {"a": "new_a", "b": "new_b"}}),
    )

    assert catalogue_state(operation.get_result()) == catalogue_state(
        MessageCatalogue("en", {"messages+intl-icu": {"a": "old_a"}, "messages": {"b": "new_b"}})
    )


def test_new_icu_messages_replace_plain_ones_in_the_icu_bucket() -> None:
    operation = TargetOperation(
        MessageCatalogue("en", {"messages": {"a": "old_a"}}),
        MessageCatalogue("en", {"messages+intl-icu": {"a": "new_a", "b": "new_b"}}),
    )

    assert catalogue_state(operation.get_result()) == catalogue_state(
        MessageCatalogue("en", {"messages+intl-icu": {"b": "new_b", "a": "new_a"}})
    )


def test_get_result_with_metadata() -> None:
    left = MessageCatalogue("en", {"messages": {"a": "old_a", "b": "old_b"}})
    left.set_metadata("a", "foo", "messages")
    left.set_metadata("b", "bar", "messages")
    right = MessageCatalogue("en", {"messages": {"b": "new_b", "c": "new_c"}})
    right.set_metadata("b", "baz", "messages")
    right.set_metadata("c", "qux", "messages")
    expected = MessageCatalogue("en", {"messages": {"b": "old_b", "c": "new_c"}})
    expected.set_metadata("b", "bar", "messages")
    expected.set_metadata("c", "qux", "messages")

    result = TargetOperation(left, right).get_result()

    assert catalogue_state(result) == catalogue_state(expected)


def test_get_result_with_metadata_from_intl_domain() -> None:
    left = MessageCatalogue("en", {"messages+intl-icu": {"a": "old_a", "b": "old_b"}})
    left.set_metadata("a", "foo", "messages+intl-icu")
    left.set_metadata("b", "bar", "messages+intl-icu")
    right = MessageCatalogue("en", {"messages+intl-icu": {"b": "new_b", "c": "new_c"}})
    right.set_metadata("b", "baz", "messages+intl-icu")
    right.set_metadata("c", "qux", "messages+intl-icu")
    expected = MessageCatalogue("en", {"messages+intl-icu": {"b": "old_b", "c": "new_c"}})
    expected.set_metadata("b", "bar", "messages+intl-icu")
    expected.set_metadata("c", "qux", "messages+intl-icu")

    result = TargetOperation(left, right).get_result()

    assert catalogue_state(result) == catalogue_state(expected)


def test_a_source_message_the_target_has_only_through_its_fallback_is_kept() -> None:
    target = MessageCatalogue("en", {"messages": {"c": "new_c"}})
    target.add_fallback_catalogue(MessageCatalogue("fr", {"messages": {"a": "fallback_a"}}))
    operation = TargetOperation(MessageCatalogue("en", {"messages": {"a": "old_a"}}), target)

    assert operation.get_messages("messages") == {"a": "old_a", "c": "new_c"}
    assert operation.get_obsolete_messages("messages") == {}


def test_a_target_message_the_source_has_only_through_its_fallback_is_not_new() -> None:
    source = MessageCatalogue("en")
    source.add_fallback_catalogue(MessageCatalogue("fr", {"messages": {"c": "fallback_c"}}))
    operation = TargetOperation(source, MessageCatalogue("en", {"messages": {"c": "new_c"}}))

    assert operation.get_new_messages("messages") == {}
