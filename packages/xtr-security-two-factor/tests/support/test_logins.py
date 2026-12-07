"""The login outcome the tests hand the second step's listeners."""

from __future__ import annotations

import pytest
from xtr_security_core.exception import AuthenticationError

from tests.support.logins import FirstFactorAuthenticator, a_login_success
from tests.support.sign_in import a_first_factor_token, a_passport, a_request

pytestmark = pytest.mark.anyio


def test_the_authenticator_supports_no_request() -> None:
    assert FirstFactorAuthenticator().supports(a_request()) is False


async def test_the_authenticator_is_never_run() -> None:
    with pytest.raises(AuthenticationError, match="ready-made"):
        _ = await FirstFactorAuthenticator().authenticate(a_request())


def test_the_authenticator_counts_a_login_as_the_users_own_act() -> None:
    assert FirstFactorAuthenticator().is_interactive() is True


def test_a_login_success_carries_the_token_on_the_main_firewall() -> None:
    token = a_first_factor_token()

    event = a_login_success(token)

    assert event.get_authenticated_token() is token
    assert event.get_firewall_name() == "main"
    assert isinstance(event.get_authenticator(), FirstFactorAuthenticator)


def test_a_login_success_carries_the_passport_the_request_and_the_previous_token() -> None:
    token, previous = a_first_factor_token(), a_first_factor_token()
    passport, request = a_passport(), a_request("/2fa_check")

    event = a_login_success(token, passport, request=request, previous_token=previous)

    assert event.get_passport() is passport
    assert event.get_request() is request
    assert event.get_previous_token() is previous
