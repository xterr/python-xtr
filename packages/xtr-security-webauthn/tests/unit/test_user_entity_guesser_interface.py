"""What finds the entity a signed-in user registers a passkey under."""

from __future__ import annotations

from xtr_security_webauthn.current_user_entity_guesser import CurrentUserEntityGuesser
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator
from xtr_security_webauthn.user_entity_guesser_interface import UserEntityGuesserInterface


def test_the_shipped_guesser_satisfies_it() -> None:
    guesser = CurrentUserEntityGuesser(
        in_memory.PublicKeyCredentialUserEntityRepository(), UserEntityGenerator()
    )

    assert isinstance(guesser, UserEntityGuesserInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), UserEntityGuesserInterface)
