from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest

from xtr_gotenberg.decorator import normalize_payload
from xtr_gotenberg.decorator._marker import (
    HEADER_NAMES_ATTRIBUTE,
    PAYLOAD_FIELDS_ATTRIBUTE,
    names_on,
)
from xtr_gotenberg.exception import InvalidNormalizerError

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator


def _normalizer() -> Callable[[str, object], Iterator[tuple[str, object]]]:
    def normalize(field: str, value: object) -> Iterator[tuple[str, object]]:
        yield field, value

    return normalize


def test_it_hands_back_the_normalizer_it_was_given() -> None:
    normalize = _normalizer()

    assert normalize_payload("cookies")(normalize) is normalize


def test_it_records_the_field_the_normalizer_writes() -> None:
    normalize = normalize_payload("cookies")(_normalizer())

    assert names_on(normalize, PAYLOAD_FIELDS_ATTRIBUTE) == ("cookies",)


def test_it_records_every_field_named() -> None:
    normalize = normalize_payload("marginTop", "marginBottom", "marginLeft")(_normalizer())

    assert names_on(normalize, PAYLOAD_FIELDS_ATTRIBUTE) == (
        "marginTop",
        "marginBottom",
        "marginLeft",
    )


def test_declaring_a_normalizer_again_adds_to_its_fields() -> None:
    normalize = normalize_payload("cookies")(normalize_payload("downloadFrom")(_normalizer()))

    assert names_on(normalize, PAYLOAD_FIELDS_ATTRIBUTE) == ("downloadFrom", "cookies")


def test_it_declares_no_header() -> None:
    normalize = normalize_payload("cookies")(_normalizer())

    assert names_on(normalize, HEADER_NAMES_ATTRIBUTE) == ()


def test_a_function_left_undecorated_writes_no_field() -> None:
    assert names_on(_normalizer(), PAYLOAD_FIELDS_ATTRIBUTE) == ()


def test_a_decorated_normalizer_still_does_what_it_did() -> None:
    normalize = normalize_payload("cookies")(_normalizer())

    assert list(normalize("cookies", [])) == [("cookies", [])]


def test_what_cannot_be_called_is_refused_naming_its_fields() -> None:
    # What a decorator written above ``@classmethod`` or ``@property`` is handed.
    mark = cast("Callable[[object], object]", normalize_payload("cookies", "downloadFrom"))

    with pytest.raises(InvalidNormalizerError, match="cookies, downloadFrom"):
        _ = mark(property())
