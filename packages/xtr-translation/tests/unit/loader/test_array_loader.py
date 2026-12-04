"""Messages handed over in memory become a catalogue, nested keys joined with dots."""

from __future__ import annotations

import pytest

from xtr_translation.exception import InvalidResourceError
from xtr_translation.loader import ArrayLoader, LoaderInterface


def test_it_is_a_loader() -> None:
    assert isinstance(ArrayLoader(), LoaderInterface)


def test_load() -> None:
    catalogue = ArrayLoader().load({"foo": "bar"}, "en", "domain1")

    assert catalogue.all("domain1") == {"foo": "bar"}
    assert catalogue.get_locale() == "en"


def test_the_domain_defaults_to_messages() -> None:
    catalogue = ArrayLoader().load({"foo": "bar"}, "en")

    assert catalogue.all("messages") == {"foo": "bar"}


def test_nested_keys_are_joined_with_dots() -> None:
    catalogue = ArrayLoader().load(
        {"key": {"key2": {"key3": "value"}, "other": "x"}, "top": "y"}, "en"
    )

    assert catalogue.all("messages") == {"key.key2.key3": "value", "key.other": "x", "top": "y"}


def test_missing_values_are_dropped() -> None:
    catalogue = ArrayLoader().load({"gone": None, "nested": {"gone": None, "kept": "v"}}, "en")

    assert catalogue.all("messages") == {"nested.kept": "v"}


def test_list_items_are_keyed_by_position() -> None:
    catalogue = ArrayLoader().load({"choices": ["one", "two"]}, "en")

    assert catalogue.all("messages") == {"choices.0": "one", "choices.1": "two"}


def test_numbers_become_their_text_and_keys_are_text() -> None:
    catalogue = ArrayLoader().load({1: 2, "pi": 3.5}, "en")

    assert catalogue.all("messages") == {"1": "2", "pi": "3.5"}


def test_nesting_deeper_than_the_interpreter_stack_still_loads() -> None:
    messages: dict[str, object] = {"leaf": "value"}
    for _ in range(5000):
        messages = {"n": messages}

    catalogue = ArrayLoader().load(messages, "en")

    assert catalogue.all("messages") == {"n." * 5000 + "leaf": "value"}


@pytest.mark.parametrize("value", [True, b"bytes", object()])
def test_a_value_that_is_no_message_is_refused(value: object) -> None:
    with pytest.raises(InvalidResourceError, match=r'"a\.b"'):
        _ = ArrayLoader().load({"a": {"b": value}}, "en")


@pytest.mark.parametrize("resource", ["text", ["a"], None])
def test_a_resource_that_is_no_mapping_is_refused(resource: object) -> None:
    with pytest.raises(InvalidResourceError, match="mapping"):
        _ = ArrayLoader().load(resource, "en")


def test_the_catalogue_records_that_it_was_read_from_no_file() -> None:
    catalogue = ArrayLoader().load({"foo": "bar"}, "en")

    assert catalogue.get_resources() == []
    assert not catalogue.is_cacheable()
