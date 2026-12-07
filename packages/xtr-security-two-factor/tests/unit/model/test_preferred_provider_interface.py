"""A user who names the second factor they would rather be asked for first."""

from __future__ import annotations

from typing import final

from tests.support.sign_in import a_user
from xtr_security_two_factor.model.preferred_provider_interface import PreferredProviderInterface


@final
class _PreferringUser:
    def get_preferred_two_factor_provider(self) -> str | None:
        return "totp"


def test_a_user_naming_a_preference_answers_to_it() -> None:
    assert isinstance(_PreferringUser(), PreferredProviderInterface)


def test_a_user_naming_none_does_not() -> None:
    assert not isinstance(a_user(), PreferredProviderInterface)
