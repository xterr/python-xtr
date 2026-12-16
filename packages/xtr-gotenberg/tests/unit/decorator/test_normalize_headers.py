from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest

from xtr_gotenberg.decorator import normalize_headers
from xtr_gotenberg.decorator._marker import (
    HEADER_NAMES_ATTRIBUTE,
    PAYLOAD_FIELDS_ATTRIBUTE,
    names_on,
)
from xtr_gotenberg.exception import InvalidNormalizerError

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

_EXTRA = "Gotenberg-Webhook-Extra-Http-Headers"
_METHOD = "Gotenberg-Webhook-Method"


def _normalizer() -> Callable[[str, object], Iterator[tuple[str, object]]]:
    def normalize(name: str, value: object) -> Iterator[tuple[str, object]]:
        yield name, value

    return normalize


def test_it_hands_back_the_normalizer_it_was_given() -> None:
    normalize = _normalizer()

    assert normalize_headers(_EXTRA)(normalize) is normalize


def test_it_records_the_header_the_normalizer_writes() -> None:
    normalize = normalize_headers(_EXTRA)(_normalizer())

    assert names_on(normalize, HEADER_NAMES_ATTRIBUTE) == (_EXTRA,)


def test_it_records_every_header_named() -> None:
    normalize = normalize_headers(_EXTRA, _METHOD)(_normalizer())

    assert names_on(normalize, HEADER_NAMES_ATTRIBUTE) == (_EXTRA, _METHOD)


def test_declaring_a_normalizer_again_adds_to_its_headers() -> None:
    normalize = normalize_headers(_EXTRA)(normalize_headers(_METHOD)(_normalizer()))

    assert names_on(normalize, HEADER_NAMES_ATTRIBUTE) == (_METHOD, _EXTRA)


def test_it_declares_no_form_field() -> None:
    normalize = normalize_headers(_EXTRA)(_normalizer())

    assert names_on(normalize, PAYLOAD_FIELDS_ATTRIBUTE) == ()


def test_a_decorated_normalizer_still_does_what_it_did() -> None:
    normalize = normalize_headers(_EXTRA)(_normalizer())

    assert list(normalize(_EXTRA, {})) == [(_EXTRA, {})]


def test_what_cannot_be_called_is_refused_naming_its_headers() -> None:
    # What a decorator written above ``@classmethod`` or ``@property`` is handed.
    mark = cast("Callable[[object], object]", normalize_headers(_EXTRA))

    with pytest.raises(InvalidNormalizerError, match=_EXTRA):
        _ = mark(property())
