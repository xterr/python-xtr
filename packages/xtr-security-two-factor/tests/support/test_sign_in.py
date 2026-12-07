"""The builders the tests run a step of the second sign-in with."""

from __future__ import annotations

import pytest
from xtr_security_http.authenticator.passport.badge.authentication_method_badge import (
    AuthenticationMethodBadge,
)

from tests.support.sign_in import a_context, a_first_factor_token, a_passport, a_request, a_user


def test_a_request_is_for_the_path_asked_on_the_test_server() -> None:
    assert str(a_request("/login").get_uri()) == "https://testserver/login"


def test_a_request_from_an_address_reports_it_as_its_client() -> None:
    assert a_request(address="203.0.113.7").get_server_params()["client"] == ("203.0.113.7", 50000)


def test_a_request_from_no_address_reports_no_client() -> None:
    assert "client" not in a_request().get_server_params()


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


@pytest.mark.anyio
async def test_a_passport_names_the_user_it_was_checked_for() -> None:
    user = a_user("bob")

    assert await a_passport(user).get_user() is user


def test_a_passport_states_a_password_unless_told_otherwise() -> None:
    badge = a_passport().get_badge(AuthenticationMethodBadge)

    assert badge is not None
    assert badge.get_methods() == ("pwd",)


def test_a_passport_stating_no_method_carries_no_method_badge() -> None:
    assert not a_passport(methods=()).has_badge(AuthenticationMethodBadge)


def test_a_context_is_of_a_password_on_the_main_firewall() -> None:
    context = a_context()

    assert context.get_user().get_user_identifier() == "ada"
    assert context.get_firewall_name() == "main"
    assert str(context.get_request().get_uri()) == "https://testserver/login"


def test_a_context_is_of_the_token_it_is_handed() -> None:
    token = a_first_factor_token(a_user("bob"))

    assert a_context(token).get_token() is token
