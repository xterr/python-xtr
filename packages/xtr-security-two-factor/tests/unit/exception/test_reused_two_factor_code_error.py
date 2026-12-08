"""A code that was right once, submitted again."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_two_factor.exception.invalid_two_factor_code_error import (
    InvalidTwoFactorCodeError,
)
from xtr_security_two_factor.exception.reused_two_factor_code_error import ReusedTwoFactorCodeError
from xtr_security_two_factor.exception.two_factor_error import TwoFactorError


def test_it_is_an_authentication_error_the_firewall_answers() -> None:
    assert issubclass(ReusedTwoFactorCodeError, AuthenticationError)


def test_it_is_a_two_factor_error() -> None:
    assert issubclass(ReusedTwoFactorCodeError, TwoFactorError)


def test_its_public_text_is_a_wrong_codes_and_tells_nothing_of_a_code_used_before() -> None:
    # Whoever guesses codes learns nothing from the answer: a code right once
    # and a code never right read alike.
    assert ReusedTwoFactorCodeError().get_message_key() == (
        InvalidTwoFactorCodeError().get_message_key()
    )
    assert "used" not in ReusedTwoFactorCodeError().get_message_key()


def test_it_stays_an_error_of_its_own() -> None:
    assert not issubclass(ReusedTwoFactorCodeError, InvalidTwoFactorCodeError)
