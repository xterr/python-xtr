"""The user that names itself to the passkey."""

from __future__ import annotations

from xtr_security_core.user.user_interface import UserInterface

from tests.support.named_users import NamedUser


def test_it_is_a_user_signing_in_with_its_identifier() -> None:
    user = NamedUser("ada@example.com", "Ada Lovelace")

    assert isinstance(user, UserInterface)
    assert user.get_user_identifier() == "ada@example.com"
    assert list(user.get_roles()) == []


def test_it_answers_the_name_it_was_given() -> None:
    user = NamedUser("ada@example.com", "Ada Lovelace")

    assert user.get_webauthn_display_name() == "Ada Lovelace"
