from __future__ import annotations

import pytest

from xtr_gotenberg.decorator._marker import (
    CONFIGURATION_NODE_ATTRIBUTE,
    HEADER_NAMES_ATTRIBUTE,
    PAYLOAD_FIELDS_ATTRIBUTE,
    attach_names,
    is_configuration_node,
    names_on,
)
from xtr_gotenberg.exception import InvalidNormalizerError


def _normalizer() -> None:
    """Stands for a method a decorator marks; each test marks a function of its own."""


def test_names_are_recorded_on_what_they_are_attached_to() -> None:
    def normalizer() -> None: ...

    attach_names(normalizer, PAYLOAD_FIELDS_ATTRIBUTE, ("cookies", "downloadFrom"))

    assert names_on(normalizer, PAYLOAD_FIELDS_ATTRIBUTE) == ("cookies", "downloadFrom")


def test_names_attached_again_follow_those_recorded_before() -> None:
    def normalizer() -> None: ...

    attach_names(normalizer, PAYLOAD_FIELDS_ATTRIBUTE, ("cookies",))
    attach_names(normalizer, PAYLOAD_FIELDS_ATTRIBUTE, ("downloadFrom",))

    assert names_on(normalizer, PAYLOAD_FIELDS_ATTRIBUTE) == ("cookies", "downloadFrom")


def test_fields_and_headers_are_recorded_apart() -> None:
    def normalizer() -> None: ...

    attach_names(normalizer, HEADER_NAMES_ATTRIBUTE, ("Gotenberg-Trace",))

    assert names_on(normalizer, PAYLOAD_FIELDS_ATTRIBUTE) == ()


def test_what_cannot_be_called_is_refused_naming_what_it_was_to_write() -> None:
    with pytest.raises(InvalidNormalizerError, match="cookies"):
        attach_names(property(), PAYLOAD_FIELDS_ATTRIBUTE, ("cookies",))


def test_what_carries_no_names_has_none() -> None:
    assert names_on(_normalizer, PAYLOAD_FIELDS_ATTRIBUTE) == ()


@pytest.mark.parametrize(
    ("recorded", "read"),
    [("cookies", ()), (["cookies"], ()), (("cookies", 7), ("cookies",))],
    ids=["text", "a list", "a tuple holding a number"],
)
def test_only_names_recorded_as_text_in_a_tuple_are_read(
    recorded: object, read: tuple[str, ...]
) -> None:
    def normalizer() -> None: ...

    setattr(normalizer, PAYLOAD_FIELDS_ATTRIBUTE, recorded)

    assert names_on(normalizer, PAYLOAD_FIELDS_ATTRIBUTE) == read


def test_a_setter_marked_true_is_a_configuration_node() -> None:
    def setter() -> None: ...

    setattr(setter, CONFIGURATION_NODE_ATTRIBUTE, True)

    assert is_configuration_node(setter)


@pytest.mark.parametrize("marked", [False, 1, "yes"])
def test_a_setter_marked_with_anything_but_true_is_no_configuration_node(marked: object) -> None:
    def setter() -> None: ...

    setattr(setter, CONFIGURATION_NODE_ATTRIBUTE, marked)

    assert not is_configuration_node(setter)


def test_an_unmarked_setter_is_no_configuration_node() -> None:
    assert not is_configuration_node(_normalizer)
