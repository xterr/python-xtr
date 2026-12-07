"""A code that was right once, submitted again."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.reused_two_factor_code_error import ReusedTwoFactorCodeError
from xtr_security_two_factor.exception.two_factor_error import TwoFactorError


def test_it_is_an_authentication_error_the_firewall_answers() -> None:
    assert issubclass(ReusedTwoFactorCodeError, AuthenticationError)


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(ReusedTwoFactorCodeError, TwoFactorError)


def test_it_carries_its_public_message_key() -> None:
    assert (
        ReusedTwoFactorCodeError().get_message_key()
        == "This verification code has already been used."
    )
