"""An argument the second step cannot work with."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.invalid_argument_error import InvalidArgumentError
from xtr_security_two_factor.exception.two_factor_error import TwoFactorError


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(InvalidArgumentError, TwoFactorError)


def test_it_is_a_value_error() -> None:
    assert issubclass(InvalidArgumentError, ValueError)


def test_it_is_no_failed_sign_in() -> None:
    assert not issubclass(InvalidArgumentError, AuthenticationError)


def test_it_carries_the_reason_it_was_raised_with() -> None:
    assert str(InvalidArgumentError("a naive instant")) == "a naive instant"
