"""What a user class implements to give the passkey a username of its own."""

from __future__ import annotations

from xtr_security_core.user.in_memory_user import InMemoryUser

from tests.support.named_users import NamedUser
from tests.support.usernamed_users import UsernamedUser
from xtr_security_webauthn.webauthn_name_interface import WebauthnNameInterface


def test_a_user_answering_a_username_satisfies_it() -> None:
    assert isinstance(UsernamedUser("u-1", "ada"), WebauthnNameInterface)


def test_a_user_answering_none_does_not() -> None:
    assert not isinstance(InMemoryUser("ada"), WebauthnNameInterface)


def test_a_user_answering_only_a_display_name_does_not() -> None:
    assert not isinstance(NamedUser("ada", "Ada"), WebauthnNameInterface)
