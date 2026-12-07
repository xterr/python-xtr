"""The base of every error the second sign-in step raises."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError, SecurityError

from xtr_security_two_factor.exception.two_factor_error import TwoFactorError


def test_it_is_a_security_error() -> None:
    assert issubclass(TwoFactorError, SecurityError)


def test_it_is_no_authentication_error_of_its_own() -> None:
    assert not issubclass(TwoFactorError, AuthenticationError)


def test_its_public_texts_are_keys_of_the_two_factor_translation_domain() -> None:
    assert TwoFactorError.TRANSLATION_DOMAIN == "two_factor"
