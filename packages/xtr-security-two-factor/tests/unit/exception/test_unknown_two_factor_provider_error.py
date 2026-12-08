"""A provider name that names no provider where one was looked up."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.two_factor_error import TwoFactorError
from xtr_security_two_factor.exception.unknown_two_factor_provider_error import (
    UnknownTwoFactorProviderError,
)


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(UnknownTwoFactorProviderError, TwoFactorError)


def test_it_is_a_value_error() -> None:
    assert issubclass(UnknownTwoFactorProviderError, ValueError)


def test_it_is_no_failed_sign_in() -> None:
    assert not issubclass(UnknownTwoFactorProviderError, AuthenticationError)


def test_it_names_the_provider_by_default() -> None:
    error = UnknownTwoFactorProviderError("totp")

    assert error.provider_name == "totp"
    assert str(error) == 'The two-factor provider "totp" is unknown.'


def test_a_raise_site_may_say_why_in_its_own_words() -> None:
    error = UnknownTwoFactorProviderError("totp", "Not pending on this token.")

    assert error.provider_name == "totp"
    assert str(error) == "Not pending on this token."
