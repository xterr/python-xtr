"""What picks the provider a pending sign-in asks for first."""

from __future__ import annotations

from xtr_security_two_factor.provider.two_factor_provider_decider import (
    TwoFactorProviderDecider,
)
from xtr_security_two_factor.provider.two_factor_provider_decider_interface import (
    TwoFactorProviderDeciderInterface,
)


def test_the_shipped_decider_answers_to_it() -> None:
    assert isinstance(TwoFactorProviderDecider(), TwoFactorProviderDeciderInterface)


def test_an_object_that_prefers_nothing_does_not() -> None:
    assert not isinstance(object(), TwoFactorProviderDeciderInterface)
