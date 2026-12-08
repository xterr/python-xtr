"""What creates the pending token a sign-in holds between its two steps."""

from __future__ import annotations

from xtr_security_two_factor.authentication.token.two_factor_token_factory import (
    TwoFactorTokenFactory,
)
from xtr_security_two_factor.authentication.token.two_factor_token_factory_interface import (
    TwoFactorTokenFactoryInterface,
)


def test_the_shipped_factory_answers_to_it() -> None:
    assert isinstance(TwoFactorTokenFactory(), TwoFactorTokenFactoryInterface)


def test_an_object_that_cannot_create_one_does_not() -> None:
    assert not isinstance(object(), TwoFactorTokenFactoryInterface)
