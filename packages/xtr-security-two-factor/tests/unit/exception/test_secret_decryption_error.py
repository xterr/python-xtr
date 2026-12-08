"""A stored secret that cannot be read back."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.secret_decryption_error import SecretDecryptionError
from xtr_security_two_factor.exception.two_factor_error import TwoFactorError


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(SecretDecryptionError, TwoFactorError)


def test_it_is_no_failed_sign_in() -> None:
    assert not issubclass(SecretDecryptionError, AuthenticationError)


def test_it_carries_the_reason_it_was_raised_with() -> None:
    assert str(SecretDecryptionError("altered")) == "altered"
