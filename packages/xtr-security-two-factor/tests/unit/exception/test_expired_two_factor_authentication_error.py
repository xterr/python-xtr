"""A second step left pending for longer than it may be."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.expired_two_factor_authentication_error import (
    ExpiredTwoFactorAuthenticationError,
)
from xtr_security_two_factor.exception.two_factor_error import TwoFactorError


def test_it_is_an_authentication_error_an_entry_point_starts_from() -> None:
    assert issubclass(ExpiredTwoFactorAuthenticationError, AuthenticationError)


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(ExpiredTwoFactorAuthenticationError, TwoFactorError)


def test_it_carries_its_public_message_key() -> None:
    assert (
        ExpiredTwoFactorAuthenticationError().get_message_key()
        == "The two-factor authentication has expired, please sign in again."
    )
