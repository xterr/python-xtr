"""A setting the second step needs, missing or unusable."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.exception.two_factor_error import TwoFactorError


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(InvalidConfigurationError, TwoFactorError)


def test_it_is_a_value_error() -> None:
    assert issubclass(InvalidConfigurationError, ValueError)


def test_it_is_no_failed_sign_in() -> None:
    assert not issubclass(InvalidConfigurationError, AuthenticationError)


def test_it_carries_the_message_naming_the_setting() -> None:
    error = InvalidConfigurationError('Set "throttling.secret" in config/packages/two_factor.py.')

    assert "throttling.secret" in str(error)
