"""The guard weighing a change of factors by the sign-in's recency alone."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from xtr_clock import MockClock
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_core.user.in_memory_user import InMemoryUser

from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding
from xtr_security_http.authentication.recency_factor_change_guard import RecencyFactorChangeGuard
from xtr_security_http.authenticator.token.post_authentication_token import PostAuthenticationToken

pytestmark = pytest.mark.anyio

_NOW = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)
_RECENT_LIFETIME = 600
_USER = InMemoryUser("ada")


def _guard() -> RecencyFactorChangeGuard:
    return RecencyFactorChangeGuard(
        AuthenticationTrustResolver(recent_lifetime=_RECENT_LIFETIME, clock=MockClock(_NOW)),
    )


def _signed_in(
    seconds_ago: int,
    method: str = AuthenticationMethod.PASSWORD,
) -> PostAuthenticationToken:
    token = PostAuthenticationToken(_USER, "main", roles=())
    token.set_authentication_proofs({method: int(_NOW.timestamp()) - seconds_ago})
    return token


async def test_a_recent_sign_in_may_change_the_factors() -> None:
    token = _signed_in(60)

    assert await _guard().standing(token, _USER, "main", "default") is FactorChangeStanding.RECENT


async def test_a_sign_in_past_the_recent_window_signs_in_again() -> None:
    token = _signed_in(_RECENT_LIFETIME + 1)

    assert await _guard().standing(token, _USER, "main", "default") is (
        FactorChangeStanding.REAUTHENTICATION_REQUIRED
    )


async def test_a_sign_in_proving_no_second_factor_is_never_asked_for_one() -> None:
    token = _signed_in(60, AuthenticationMethod.PASSWORD)

    standings = {
        await _guard().standing(token, _USER, firewall_name, realm)
        for firewall_name, realm in (("main", "default"), ("admin", "staff"))
    }

    assert standings == {FactorChangeStanding.RECENT}
