"""The factory of the context the package ships."""

from __future__ import annotations

import pytest
from xtr_security_core.authentication.token.null_token import NullToken
from xtr_security_core.exception import InvalidArgumentError

from tests.support.sign_in import a_first_factor_token, a_passport, a_request
from xtr_security_two_factor.authentication_context import AuthenticationContext
from xtr_security_two_factor.authentication_context_factory import AuthenticationContextFactory


def test_it_creates_the_context_of_the_first_factor_it_is_handed() -> None:
    request, token, passport = a_request("/login"), a_first_factor_token(), a_passport()

    context = AuthenticationContextFactory().create(request, token, passport, "admin")

    assert isinstance(context, AuthenticationContext)
    assert context.get_request() is request
    assert context.get_token() is token
    assert context.get_passport() is passport
    assert context.get_firewall_name() == "admin"


def test_it_creates_the_context_in_the_realm_it_is_handed() -> None:
    context = AuthenticationContextFactory().create(
        a_request("/login"),
        a_first_factor_token(),
        a_passport(),
        "admin",
        realm="staff",
    )

    assert context.get_realm() == "staff"


def test_a_token_carrying_no_user_is_refused() -> None:
    with pytest.raises(InvalidArgumentError):
        _ = AuthenticationContextFactory().create(a_request(), NullToken(), a_passport(), "main")
