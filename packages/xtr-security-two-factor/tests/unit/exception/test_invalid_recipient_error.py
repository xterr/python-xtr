"""An email address a user typed that names no mailbox."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.invalid_recipient_error import InvalidRecipientError
from xtr_security_two_factor.exception.two_factor_error import TwoFactorError


def test_it_is_a_two_factor_error_and_a_bad_value() -> None:
    assert issubclass(InvalidRecipientError, TwoFactorError)
    assert issubclass(InvalidRecipientError, ValueError)


def test_it_is_no_failed_sign_in() -> None:
    assert not issubclass(InvalidRecipientError, AuthenticationError)
