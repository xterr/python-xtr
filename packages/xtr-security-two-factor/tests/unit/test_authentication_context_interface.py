"""What the second step knows of the first factor it follows."""

from __future__ import annotations

from tests.support.sign_in import a_context
from xtr_security_two_factor.authentication_context_interface import (
    AuthenticationContextInterface,
)


def test_the_shipped_context_answers_to_it() -> None:
    assert isinstance(a_context(), AuthenticationContextInterface)


def test_an_object_that_holds_no_first_factor_does_not() -> None:
    assert not isinstance(object(), AuthenticationContextInterface)
