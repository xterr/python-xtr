"""The name a user gives a passkey, kept as it reads."""

from __future__ import annotations

import pytest

from xtr_security_webauthn._label import MAX_LABEL_LENGTH, normalized_label
from xtr_security_webauthn.exception import InvalidDataError


def test_a_label_is_kept_as_written() -> None:
    assert normalized_label("Work laptop") == "Work laptop"


def test_surrounding_spaces_are_trimmed() -> None:
    assert normalized_label("  Phone  ") == "Phone"


def test_a_decomposed_label_is_stored_composed() -> None:
    assert normalized_label("Cafe\u0301") == "Caf\u00e9"


def test_the_longest_label_is_kept() -> None:
    assert normalized_label("a" * MAX_LABEL_LENGTH) == "a" * 64


def test_a_label_one_character_too_long_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = normalized_label("a" * 65)


def test_the_length_is_counted_once_composed() -> None:
    assert len(normalized_label("e\u0301" * 64)) == 64


@pytest.mark.parametrize("text", ["", "   ", "\t\n"])
def test_a_label_with_nothing_to_read_is_refused(text: str) -> None:
    with pytest.raises(InvalidDataError):
        _ = normalized_label(text)


@pytest.mark.parametrize(
    "text",
    [
        "a\u0007b",  # a control character (Cc)
        "a\nb",  # a line break inside it (Cc)
        "evil\u202egnp.exe",  # a right-to-left override (Cf)
        "pay\u200bpal",  # a zero-width space (Cf)
        "\ufeffkey",  # a byte order mark (Cf)
    ],
)
def test_a_control_or_format_character_is_refused(text: str) -> None:
    with pytest.raises(InvalidDataError):
        _ = normalized_label(text)


@pytest.mark.parametrize("text", ["key\ud800", "\udfffkey", "a\udbff\udc00b"])
def test_a_lone_surrogate_is_refused(text: str) -> None:
    with pytest.raises(InvalidDataError):
        _ = normalized_label(text)
