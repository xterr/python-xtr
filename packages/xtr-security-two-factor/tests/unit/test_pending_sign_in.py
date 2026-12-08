"""The pending sign-in a firewall's storage holds, and how long it lasts."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from xtr_clock import MockClock
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor._pending_sign_in import drop_if_expired, has_expired, pending_sign_in
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.exception import ExpiredTwoFactorAuthenticationError

if TYPE_CHECKING:
    from xtr_security_core.authentication.token.token_interface import TokenInterface

_STARTED = 1_700_000_000


def _at(seconds_later: int) -> MockClock:
    return MockClock(datetime.fromtimestamp(_STARTED + seconds_later, tz=UTC))


def _pending(firewall_name: str = "main") -> TwoFactorToken:
    return TwoFactorToken(a_first_factor_token(), firewall_name, ["totp"], _STARTED)


def _holding(token: TokenInterface) -> TokenStorage:
    storage = TokenStorage()
    storage.set_token(token)
    return storage


@pytest.mark.parametrize(
    ("seconds_later", "expired"),
    [(0, False), (599, False), (600, True), (3600, True)],
)
def test_a_pending_sign_in_lasts_its_lifetime_from_when_it_started(
    seconds_later: int,
    expired: bool,
) -> None:
    assert has_expired(_pending(), 600, _at(seconds_later)) is expired


def test_the_pending_sign_in_the_storage_holds_is_found() -> None:
    pending = _pending()

    assert pending_sign_in(_holding(pending)) is pending


def test_a_pending_sign_in_another_firewall_of_the_context_began_is_found() -> None:
    pending = _pending("admin")

    assert pending_sign_in(_holding(pending)) is pending


def test_a_finished_sign_in_is_no_pending_one() -> None:
    assert pending_sign_in(_holding(a_first_factor_token())) is None


def test_an_empty_storage_holds_no_pending_sign_in() -> None:
    assert pending_sign_in(TokenStorage()) is None


def test_a_pending_sign_in_within_its_lifetime_is_kept() -> None:
    pending = _pending()
    storage = _holding(pending)

    drop_if_expired(storage, pending, pending_lifetime=600, clock=_at(599), firewall_name="main")

    assert storage.get_token() is pending


def test_a_pending_sign_in_past_its_lifetime_is_dropped_naming_the_firewall() -> None:
    pending = _pending()
    storage = _holding(pending)

    with pytest.raises(ExpiredTwoFactorAuthenticationError, match='"main" outlived its 600'):
        drop_if_expired(
            storage,
            pending,
            pending_lifetime=600,
            clock=_at(600),
            firewall_name="main",
        )

    assert storage.get_token() is None
