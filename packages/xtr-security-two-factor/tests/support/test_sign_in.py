"""The builders the tests run a step of the second sign-in with."""

from __future__ import annotations

from tests.support.sign_in import a_first_factor_token, a_request, a_user


def test_a_request_is_for_the_path_asked_on_the_test_server() -> None:
    assert str(a_request("/login").get_uri()) == "https://testserver/login"


def test_a_user_carries_its_identifier_and_roles() -> None:
    user = a_user("bob", ["ROLE_ADMIN"])

    assert user.get_user_identifier() == "bob"
    assert tuple(user.get_roles()) == ("ROLE_ADMIN",)


def test_a_first_factor_token_fixes_the_users_roles_on_the_firewall() -> None:
    token = a_first_factor_token(a_user("bob", ["ROLE_ADMIN"]), "admin")

    assert token.get_user_identifier() == "bob"
    assert token.get_role_names() == ("ROLE_ADMIN",)
    assert token.get_firewall_name() == "admin"


def test_a_first_factor_token_is_for_ada_when_no_user_is_named() -> None:
    assert a_first_factor_token().get_user_identifier() == "ada"
