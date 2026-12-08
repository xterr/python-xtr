"""What a way of proving the second factor answers to."""

from __future__ import annotations

from tests.support.providers import FakeProvider
from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
)


def test_a_provider_answers_to_it() -> None:
    assert isinstance(FakeProvider(), TwoFactorProviderInterface)


def test_an_object_that_checks_no_code_does_not() -> None:
    assert not isinstance(object(), TwoFactorProviderInterface)
