"""What a user class implements to name itself to the passkey."""

from __future__ import annotations

from xtr_security_core.user.in_memory_user import InMemoryUser

from tests.support.named_users import NamedUser
from xtr_security_webauthn.webauthn_display_name_interface import WebauthnDisplayNameInterface


def test_a_user_answering_a_display_name_satisfies_it() -> None:
    assert isinstance(NamedUser("ada", "Ada"), WebauthnDisplayNameInterface)


def test_a_user_answering_none_does_not() -> None:
    assert not isinstance(InMemoryUser("ada"), WebauthnDisplayNameInterface)
