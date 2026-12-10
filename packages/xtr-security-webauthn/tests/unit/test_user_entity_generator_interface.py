"""What makes the entity of a user registering a first passkey."""

from __future__ import annotations

from xtr_security_webauthn.user_entity_generator import UserEntityGenerator
from xtr_security_webauthn.user_entity_generator_interface import UserEntityGeneratorInterface


def test_the_shipped_generator_satisfies_it() -> None:
    assert isinstance(UserEntityGenerator(), UserEntityGeneratorInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), UserEntityGeneratorInterface)
