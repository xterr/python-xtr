"""What builds the context the second step decides on."""

from __future__ import annotations

from xtr_security_two_factor.authentication_context_factory import AuthenticationContextFactory
from xtr_security_two_factor.authentication_context_factory_interface import (
    AuthenticationContextFactoryInterface,
)


def test_the_shipped_factory_answers_to_it() -> None:
    assert isinstance(AuthenticationContextFactory(), AuthenticationContextFactoryInterface)


def test_an_object_that_cannot_create_one_does_not() -> None:
    assert not isinstance(object(), AuthenticationContextFactoryInterface)
