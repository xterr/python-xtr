"""The factory a pending token is created by, when the first factor succeeds."""

from __future__ import annotations

from datetime import UTC, datetime

from xtr_clock import MockClock, SystemClock

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_factory import (
    TwoFactorTokenFactory,
)

_NOW = 1_700_000_000


def test_it_creates_a_pending_token_over_the_first_factors_token() -> None:
    first_factor = a_first_factor_token()

    token = TwoFactorTokenFactory(MockClock(datetime.fromtimestamp(_NOW, tz=UTC))).create(
        first_factor,
        "main",
        ["totp", "backup_code"],
    )

    assert isinstance(token, TwoFactorToken)
    assert token.get_authenticated_token() is first_factor
    assert token.get_firewall_name() == "main"
    assert token.get_two_factor_providers() == ("totp", "backup_code")


def test_the_step_starts_when_its_clock_says() -> None:
    factory = TwoFactorTokenFactory(MockClock(datetime.fromtimestamp(_NOW, tz=UTC)))

    token = factory.create(a_first_factor_token(), "main", ["totp"])

    assert token.get_started_at() == _NOW


def test_it_reads_the_system_clock_when_handed_none() -> None:
    before = int(SystemClock().now().timestamp())

    token = TwoFactorTokenFactory().create(a_first_factor_token(), "main", ["totp"])

    assert before <= token.get_started_at() <= int(SystemClock().now().timestamp())
