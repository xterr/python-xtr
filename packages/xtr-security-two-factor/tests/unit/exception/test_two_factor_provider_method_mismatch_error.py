"""A provider recording its proof under another method than it was declared with."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.two_factor_error import TwoFactorError
from xtr_security_two_factor.exception.two_factor_provider_method_mismatch_error import (
    TwoFactorProviderMethodMismatchError,
)


def _mismatch() -> TwoFactorProviderMethodMismatchError:
    return TwoFactorProviderMethodMismatchError("sms", declared_method="sms", actual_method="otp")


def test_it_is_an_authentication_error_the_firewall_answers() -> None:
    assert issubclass(TwoFactorProviderMethodMismatchError, AuthenticationError)


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(TwoFactorProviderMethodMismatchError, TwoFactorError)


def test_it_names_the_provider_and_both_methods() -> None:
    error = _mismatch()

    assert (error.provider_name, error.declared_method, error.actual_method) == (
        "sms",
        "sms",
        "otp",
    )
    assert str(error) == (
        'The two-factor provider "sms" records its proof under "otp", and is declared as '
        'recording it under "sms".'
    )


def test_its_public_key_names_no_provider_and_its_data_does() -> None:
    error = _mismatch()

    assert error.get_message_key() == "Two-factor provider misconfigured."
    assert error.get_message_data() == {
        "%provider%": "sms",
        "%declared_method%": "sms",
        "%actual_method%": "otp",
    }


def test_it_is_rebuilt_from_a_session_with_what_its_data_kept() -> None:
    error = _mismatch()

    rebuilt = TwoFactorProviderMethodMismatchError.from_session(
        error.get_message_key(),
        error.get_message_data(),
    )

    assert (rebuilt.provider_name, rebuilt.declared_method, rebuilt.actual_method) == (
        "sms",
        "sms",
        "otp",
    )


def test_a_session_that_kept_nothing_rebuilds_one_naming_nothing() -> None:
    rebuilt = TwoFactorProviderMethodMismatchError.from_session(
        "Two-factor provider misconfigured.",
        {},
    )

    assert (rebuilt.provider_name, rebuilt.declared_method, rebuilt.actual_method) == (
        None,
        None,
        None,
    )
