"""Every error the package raises is a two-factor error, and the subpackage exports them all."""

from __future__ import annotations

import xtr_security_two_factor.exception as exception_package
from xtr_security_two_factor.exception import (
    AuthCodeNotSentError,
    ExpiredTwoFactorAuthenticationError,
    InvalidArgumentError,
    InvalidConfigurationError,
    InvalidRecipientError,
    InvalidTwoFactorCodeError,
    ReusedTwoFactorCodeError,
    SecretDecryptionError,
    TwoFactorError,
    TwoFactorProviderLogicError,
    TwoFactorProviderMethodMismatchError,
    TwoFactorProviderNotFoundError,
    UnexpectedTokenError,
    UnknownTwoFactorProviderError,
)

_ERRORS: tuple[type[Exception], ...] = (
    AuthCodeNotSentError,
    ExpiredTwoFactorAuthenticationError,
    InvalidArgumentError,
    InvalidConfigurationError,
    InvalidRecipientError,
    InvalidTwoFactorCodeError,
    ReusedTwoFactorCodeError,
    SecretDecryptionError,
    TwoFactorError,
    TwoFactorProviderLogicError,
    TwoFactorProviderMethodMismatchError,
    TwoFactorProviderNotFoundError,
    UnexpectedTokenError,
    UnknownTwoFactorProviderError,
)


def test_it_exports_every_error_and_nothing_else() -> None:
    assert sorted(error.__name__ for error in _ERRORS) == sorted(exception_package.__all__)


def test_every_error_is_a_two_factor_error() -> None:
    strays = [error.__name__ for error in _ERRORS if not issubclass(error, TwoFactorError)]

    assert strays == []


def test_what_it_exports_is_sorted() -> None:
    assert list(exception_package.__all__) == sorted(exception_package.__all__)
