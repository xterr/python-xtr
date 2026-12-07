"""A token of another kind where a pending second step was expected."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.two_factor_error import TwoFactorError
from xtr_security_two_factor.exception.unexpected_token_error import UnexpectedTokenError


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(UnexpectedTokenError, TwoFactorError)


def test_it_is_no_failed_sign_in() -> None:
    assert not issubclass(UnexpectedTokenError, AuthenticationError)


def test_it_carries_the_reason_it_was_raised_with() -> None:
    assert str(UnexpectedTokenError("no pending token")) == "no pending token"
