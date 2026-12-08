"""The outcome of one first factor, handed to what decides the second step."""

from __future__ import annotations

import pytest
from xtr_security_core.authentication.token.null_token import NullToken
from xtr_security_core.exception import InvalidArgumentError

from tests.support.sign_in import a_first_factor_token, a_passport, a_request, a_user
from xtr_security_two_factor.authentication_context import AuthenticationContext


def test_it_holds_the_request_the_token_and_the_passport_of_the_first_factor() -> None:
    request, token, passport = a_request("/login"), a_first_factor_token(), a_passport()

    context = AuthenticationContext(request, token, passport, "main")

    assert context.get_request() is request
    assert context.get_token() is token
    assert context.get_passport() is passport


def test_its_user_is_the_one_the_token_carries() -> None:
    user = a_user()

    context = AuthenticationContext(a_request(), a_first_factor_token(user), a_passport(), "main")

    assert context.get_user() is user


def test_it_names_the_firewall_the_sign_in_runs_on() -> None:
    context = AuthenticationContext(a_request(), a_first_factor_token(), a_passport(), "admin")

    assert context.get_firewall_name() == "admin"


def test_it_names_the_realm_the_firewall_keeps_second_factors_under() -> None:
    context = AuthenticationContext(
        a_request(),
        a_first_factor_token(),
        a_passport(),
        "admin",
        realm="staff",
    )

    assert context.get_realm() == "staff"


def test_its_realm_is_the_default_one_unless_named() -> None:
    context = AuthenticationContext(a_request(), a_first_factor_token(), a_passport(), "main")

    assert context.get_realm() == "default"


def test_a_token_carrying_no_user_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="carrying a user"):
        _ = AuthenticationContext(a_request(), NullToken(), a_passport(), "main")


def test_an_empty_firewall_name_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="firewall_name"):
        _ = AuthenticationContext(a_request(), a_first_factor_token(), a_passport(), "")


def test_an_empty_realm_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="realm"):
        _ = AuthenticationContext(
            a_request(),
            a_first_factor_token(),
            a_passport(),
            "main",
            realm="",
        )
