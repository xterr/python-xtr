"""A code checked for a provider the application never registered."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.two_factor_error import TwoFactorError
from xtr_security_two_factor.exception.two_factor_provider_not_found_error import (
    TwoFactorProviderNotFoundError,
)


def test_it_is_an_authentication_error_the_firewall_answers() -> None:
    assert issubclass(TwoFactorProviderNotFoundError, AuthenticationError)


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(TwoFactorProviderNotFoundError, TwoFactorError)


def test_it_names_the_provider_it_did_not_find() -> None:
    error = TwoFactorProviderNotFoundError("totp")

    assert error.provider_name == "totp"
    assert '"totp"' in str(error)


def test_its_public_key_names_no_provider_and_its_data_does() -> None:
    error = TwoFactorProviderNotFoundError("totp")

    assert error.get_message_key() == "Two-factor provider not found."
    assert error.get_message_data() == {"%provider%": "totp"}


def test_it_is_rebuilt_from_a_session_with_the_provider_its_data_kept() -> None:
    error = TwoFactorProviderNotFoundError("totp")

    rebuilt = TwoFactorProviderNotFoundError.from_session(
        error.get_message_key(),
        error.get_message_data(),
    )

    assert rebuilt.provider_name == "totp"


def test_a_session_that_kept_no_provider_rebuilds_one_naming_none() -> None:
    rebuilt = TwoFactorProviderNotFoundError.from_session("Two-factor provider not found.", {})

    assert rebuilt.provider_name is None
