"""What a token standing for a sign-in halfway through answers to."""

from __future__ import annotations

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)


def test_a_pending_token_answers_to_it() -> None:
    assert isinstance(
        TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000),
        TwoFactorTokenInterface,
    )


def test_a_signed_in_token_does_not() -> None:
    assert not isinstance(a_first_factor_token(), TwoFactorTokenInterface)
