"""An email of the second step the mailer could not send."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.auth_code_not_sent_error import AuthCodeNotSentError
from xtr_security_two_factor.exception.two_factor_error import TwoFactorError


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(AuthCodeNotSentError, TwoFactorError)


def test_it_is_no_failed_sign_in() -> None:
    assert not issubclass(AuthCodeNotSentError, AuthenticationError)


def test_it_carries_the_reason_it_was_raised_with() -> None:
    assert str(AuthCodeNotSentError("refused")) == "refused"
