"""The user that gives the passkey picker a username of its own."""

from __future__ import annotations

from xtr_security_core.user.user_interface import UserInterface

from tests.support.usernamed_users import UsernamedUser


def test_it_is_a_user_signing_in_with_its_identifier() -> None:
    user = UsernamedUser("u-1", "ada")

    assert isinstance(user, UserInterface)
    assert user.get_user_identifier() == "u-1"
    assert list(user.get_roles()) == []


def test_it_answers_the_username_it_was_given() -> None:
    assert UsernamedUser("u-1", "ada").get_webauthn_name() == "ada"
