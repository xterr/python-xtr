"""What a stored user entity answers to."""

from __future__ import annotations

from tests.support.records import a_user_entity
from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface


def test_the_shipped_entity_satisfies_it() -> None:
    assert isinstance(a_user_entity(), UserEntityInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), UserEntityInterface)
