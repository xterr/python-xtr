"""What tells the identifier a user provider loads a user by from the one typed."""

from __future__ import annotations

from typing import final

from xtr_security_webauthn.user_identifier_normalizer_interface import (
    UserIdentifierNormalizerInterface,
)


@final
class _LowerCase:
    def normalize(self, identifier: str) -> str:
        return identifier.lower()


def test_a_class_normalising_identifiers_satisfies_it() -> None:
    assert isinstance(_LowerCase(), UserIdentifierNormalizerInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), UserIdentifierNormalizerInterface)
