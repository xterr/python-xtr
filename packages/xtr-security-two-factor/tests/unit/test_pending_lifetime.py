"""How long a pending sign-in lasts, measured from when its second step started."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from xtr_clock import MockClock

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor._pending_lifetime import has_expired
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken

_STARTED = 1_700_000_000


def _at(seconds_later: int) -> MockClock:
    return MockClock(datetime.fromtimestamp(_STARTED + seconds_later, tz=UTC))


@pytest.mark.parametrize(
    ("seconds_later", "expired"),
    [(0, False), (599, False), (600, True), (3600, True)],
)
def test_a_pending_sign_in_lasts_its_lifetime_from_when_it_started(
    seconds_later: int,
    expired: bool,
) -> None:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], _STARTED)

    assert has_expired(pending, 600, _at(seconds_later)) is expired
