from __future__ import annotations

import pytest

from xtr_translation.exception import LogicError, UnsupportedSchemeError


def test_it_is_a_logic_error() -> None:
    assert issubclass(UnsupportedSchemeError, LogicError)


@pytest.mark.parametrize(
    ("expected", "name", "supported"),
    [
        ('The "somethingElse" scheme is not supported.', None, []),
        ('The "somethingElse" scheme is not supported.', "foo", []),
        (
            (
                'The "somethingElse" scheme is not supported; '
                'supported schemes for translation provider "one" are: "one", "two".'
            ),
            "one",
            ["one", "two"],
        ),
    ],
)
def test_it_lists_the_supported_schemes_when_it_knows_them(
    expected: str, name: str | None, supported: list[str]
) -> None:
    assert str(UnsupportedSchemeError("somethingElse", name, supported)) == expected


def test_it_carries_what_it_was_told() -> None:
    error = UnsupportedSchemeError("other", "loco", ["null"])

    assert error.scheme == "other"
    assert error.name == "loco"
    assert error.supported == ("null",)
