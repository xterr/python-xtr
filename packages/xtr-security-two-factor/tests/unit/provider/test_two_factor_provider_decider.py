"""Asking a user who says which second factor they prefer for that one first."""

from __future__ import annotations

from typing import final

import pytest

from tests.support.sign_in import a_context, a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication_context import AuthenticationContext
from xtr_security_two_factor.provider.two_factor_provider_decider import (
    TwoFactorProviderDecider,
)

pytestmark = pytest.mark.anyio


@final
class _PreferringUser:
    """A user of an application whose user class names the factor it prefers."""

    def __init__(self, preferred: str | None) -> None:
        self._preferred = preferred

    def get_user_identifier(self) -> str:
        return "ada"

    def get_roles(self) -> tuple[str, ...]:
        return ("ROLE_USER",)

    def get_preferred_two_factor_provider(self) -> str | None:
        return self._preferred


def _context_of(user: _PreferringUser) -> AuthenticationContext:
    return a_context(a_first_factor_token(user))


async def _preference(context: AuthenticationContext) -> str | None:
    pending = TwoFactorToken(context.get_token(), "main", ["totp", "email"], 1_700_000_000)
    return await TwoFactorProviderDecider().get_preferred_two_factor_provider(
        ("totp", "email"),
        pending,
        context,
    )


async def test_the_factor_a_user_prefers_is_the_one_asked_for_first() -> None:
    assert await _preference(_context_of(_PreferringUser("email"))) == "email"


async def test_a_user_preferring_none_keeps_the_registration_order() -> None:
    assert await _preference(_context_of(_PreferringUser(None))) is None


async def test_a_user_who_says_nothing_keeps_the_registration_order() -> None:
    assert await _preference(a_context()) is None
