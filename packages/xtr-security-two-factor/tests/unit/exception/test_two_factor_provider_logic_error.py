"""A provider used out of the order the second step runs in."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.two_factor_error import TwoFactorError
from xtr_security_two_factor.exception.two_factor_provider_logic_error import (
    TwoFactorProviderLogicError,
)


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(TwoFactorProviderLogicError, TwoFactorError)


def test_it_is_no_failed_sign_in() -> None:
    assert not issubclass(TwoFactorProviderLogicError, AuthenticationError)


def test_it_carries_the_reason_it_was_raised_with() -> None:
    assert str(TwoFactorProviderLogicError("not prepared")) == "not prepared"
