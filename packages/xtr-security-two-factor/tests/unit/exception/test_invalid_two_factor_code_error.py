"""A code that does not prove the provider it was submitted for."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.invalid_two_factor_code_error import (
    InvalidTwoFactorCodeError,
)
from xtr_security_two_factor.exception.two_factor_error import TwoFactorError


def test_it_is_an_authentication_error_the_firewall_answers() -> None:
    assert issubclass(InvalidTwoFactorCodeError, AuthenticationError)


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(InvalidTwoFactorCodeError, TwoFactorError)


def test_it_carries_its_public_message_key() -> None:
    assert InvalidTwoFactorCodeError().get_message_key() == "The verification code is not valid."


def test_it_is_rebuilt_from_a_session_as_itself() -> None:
    error = InvalidTwoFactorCodeError()

    rebuilt = InvalidTwoFactorCodeError.from_session(
        error.get_message_key(),
        error.get_message_data(),
    )

    assert type(rebuilt) is InvalidTwoFactorCodeError
    assert rebuilt.get_message_key() == error.get_message_key()
