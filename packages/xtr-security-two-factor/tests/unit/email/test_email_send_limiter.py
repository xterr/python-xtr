"""Holding back the codes sent by email: the wait between two, and the limits on how many."""

from __future__ import annotations

import asyncio
import re
from datetime import timedelta
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_clock import MockClock
from xtr_rate_limiter import InMemoryStorage, LimiterConfig, RateLimiterFactory, StorageInterface

from tests.support.emails import SECRET, a_send_limiter
from tests.support.models import NOW
from xtr_security_two_factor.email.email_send_limiter import EmailSendLimiter
from xtr_security_two_factor.exception import InvalidConfigurationError

if TYPE_CHECKING:
    from xtr_rate_limiter.limiter_state_interface import LimiterStateInterface

pytestmark = pytest.mark.anyio


@final
class _RecordingStorage(StorageInterface):
    """Keeps states in this process, writing down the id each was saved under."""

    def __init__(self) -> None:
        self._held = InMemoryStorage(MockClock(NOW))
        self.saved: list[str] = []

    @override
    async def save(self, state: LimiterStateInterface, /) -> None:
        self.saved.append(state.id)
        await self._held.save(state)

    @override
    async def fetch(self, state_id: str, /) -> LimiterStateInterface | None:
        return await self._held.fetch(state_id)

    @override
    async def delete(self, state_id: str, /) -> None:
        await self._held.delete(state_id)


def _sent_by(
    *,
    purpose: str = "sign_in",
    user_identifier: str = "ada",
    recipient: str = "ada@example.com",
    realm: str = "default",
) -> dict[str, str]:
    return {
        "realm": realm,
        "user_identifier": user_identifier,
        "purpose": purpose,
        "recipient": recipient,
    }


async def _sends(limiter: EmailSendLimiter, count: int, **sent_by: str) -> list[int]:
    """Claim and send ``count`` codes, each counted when its slot was won; return each wait."""
    waits: list[int] = []
    for _ in range(count):
        waited = await limiter.claim(**_sent_by(**sent_by))
        if waited == 0:
            await limiter.count_sent(**_sent_by(**sent_by))
        waits.append(waited)
    return waits


# The send slot


async def test_a_code_claimed_holds_the_next_back_for_the_interval() -> None:
    clock = MockClock(NOW)
    limiter = a_send_limiter(clock, resend_interval=60)
    _ = await _sends(limiter, 1)
    clock.sleep(20)

    assert await _sends(limiter, 1) == [40]


async def test_once_the_interval_passed_the_slot_is_free_again() -> None:
    clock = MockClock(NOW)
    limiter = a_send_limiter(clock, resend_interval=60)
    _ = await _sends(limiter, 1)
    clock.sleep(60)

    assert await _sends(limiter, 1) == [0]


async def test_two_claiming_at_once_win_one_slot() -> None:
    limiter = a_send_limiter(MockClock(NOW), resend_interval=60)

    claims = await asyncio.gather(*(limiter.claim(**_sent_by()) for _ in range(2)))

    assert sorted(claims) == [0, 60]


async def test_a_slot_claimed_and_never_sent_still_holds_the_next_back() -> None:
    limiter = a_send_limiter(MockClock(NOW), resend_interval=60)
    _ = await limiter.claim(**_sent_by())

    assert await limiter.claim(**_sent_by()) == 60


async def test_the_slot_is_kept_per_purpose() -> None:
    limiter = a_send_limiter(MockClock(NOW))
    _ = await _sends(limiter, 1)

    assert await _sends(limiter, 1, purpose="enrollment") == [0]


async def test_with_no_interval_there_is_no_slot_to_wait_for() -> None:
    limiter = a_send_limiter(MockClock(NOW), resend_interval=0)

    assert await _sends(limiter, 3) == [0, 0, 0]


# The limits


async def test_the_codes_within_the_limit_are_counted() -> None:
    assert await _sends(a_send_limiter(MockClock(NOW), resend_interval=0), 5) == [0] * 5


async def test_one_past_the_limit_is_told_the_seconds_to_wait() -> None:
    limiter = a_send_limiter(MockClock(NOW), resend_interval=0)
    _ = await _sends(limiter, 5)

    waited = await _sends(limiter, 1)

    assert 0 < waited[0] <= 3600


async def test_a_code_never_sent_is_not_counted_against_the_limit() -> None:
    limiter = a_send_limiter(MockClock(NOW), send_limit=1, resend_interval=0)
    for _ in range(3):
        _ = await limiter.claim(**_sent_by())

    assert await _sends(limiter, 1) == [0]


async def test_a_code_past_the_limit_claims_no_slot() -> None:
    clock = MockClock(NOW)
    storage = _RecordingStorage()
    limiter = a_send_limiter(clock, send_limit=1, resend_interval=60, storage=storage)
    _ = await _sends(limiter, 1)
    clock.sleep(60)
    saved = len(storage.saved)

    assert (await _sends(limiter, 1))[0] > 60
    assert len(storage.saved) == saved


async def test_the_limit_is_counted_per_purpose_user_and_realm() -> None:
    limiter = a_send_limiter(MockClock(NOW), send_limit=1, resend_interval=0)
    _ = await _sends(limiter, 1)

    assert await _sends(limiter, 1, purpose="enrollment", recipient="new@example.com") == [0]
    assert await _sends(limiter, 1, user_identifier="bob") == [0]
    assert await _sends(limiter, 1, realm="admin") == [0]


async def test_an_hour_later_a_code_is_counted_again() -> None:
    clock = MockClock(NOW)
    limiter = a_send_limiter(clock, resend_interval=0)
    _ = await _sends(limiter, 5)

    clock.sleep(timedelta(hours=1).total_seconds())

    assert await _sends(limiter, 1) == [0]


async def test_an_address_is_sent_no_more_enrolment_codes_than_its_limit_whoever_asks() -> None:
    limiter = a_send_limiter(MockClock(NOW))
    for user_identifier in ("ada", "bob", "eve"):
        _ = await _sends(
            limiter,
            1,
            purpose="enrollment",
            user_identifier=user_identifier,
            recipient="target@example.com",
        )

    waited = await _sends(
        limiter,
        1,
        purpose="enrollment",
        user_identifier="mallory",
        recipient="target@example.com",
    )

    assert waited[0] > 0


async def test_a_code_the_users_limit_holds_back_costs_the_address_nothing() -> None:
    clock = MockClock(NOW)
    limiter = a_send_limiter(clock, send_limit=1, recipient_send_limit=2, resend_interval=0)
    to_the_target = {"purpose": "enrollment", "recipient": "target@example.com"}
    _ = await _sends(limiter, 1, **to_the_target)
    assert (await _sends(limiter, 1, **to_the_target))[0] > 0

    assert await _sends(limiter, 1, user_identifier="bob", **to_the_target) == [0]


@pytest.mark.parametrize("spelling", ["TARGET@Example.com", "target+again@example.com"])
async def test_an_address_spelled_otherwise_is_counted_as_the_same_mailbox(spelling: str) -> None:
    limiter = a_send_limiter(MockClock(NOW), recipient_send_limit=1)
    _ = await _sends(limiter, 1, purpose="enrollment", recipient="target@example.com")

    waited = await _sends(
        limiter,
        1,
        purpose="enrollment",
        user_identifier="bob",
        recipient=spelling,
    )

    assert waited[0] > 0


async def test_a_sign_in_code_is_not_counted_against_the_address() -> None:
    limiter = a_send_limiter(MockClock(NOW), recipient_send_limit=1, resend_interval=0)

    assert await _sends(limiter, 2, recipient="ada@example.com") == [0, 0]


async def test_text_that_is_no_address_is_counted_as_it_stands() -> None:
    limiter = a_send_limiter(MockClock(NOW), recipient_send_limit=1)
    _ = await _sends(limiter, 1, purpose="enrollment", recipient="No-Address")

    waited = await _sends(
        limiter,
        1,
        purpose="enrollment",
        user_identifier="bob",
        recipient="no-address",
    )

    assert waited[0] > 0


# The wait, read


async def test_no_wait_is_told_before_any_code() -> None:
    assert await a_send_limiter(MockClock(NOW)).available_in(**_sent_by()) == 0


async def test_the_wait_told_is_the_slots() -> None:
    clock = MockClock(NOW)
    limiter = a_send_limiter(clock, resend_interval=60)
    _ = await _sends(limiter, 1)
    clock.sleep(15)

    assert await limiter.available_in(**_sent_by()) == 45


async def test_the_wait_told_is_the_limits_once_it_is_reached() -> None:
    limiter = a_send_limiter(MockClock(NOW), send_limit=1, resend_interval=60)
    _ = await _sends(limiter, 1)

    assert await limiter.available_in(**_sent_by()) == 3600


async def test_reading_the_wait_counts_nothing() -> None:
    limiter = a_send_limiter(MockClock(NOW), send_limit=1)
    for _ in range(3):
        _ = await limiter.available_in(**_sent_by())

    assert await _sends(limiter, 1) == [0]


# The keys


async def test_the_counting_keys_name_neither_the_user_nor_the_address() -> None:
    storage = _RecordingStorage()
    clock = MockClock(NOW)
    factory = RateLimiterFactory(
        "sends",
        LimiterConfig("fixed_window", limit=5, interval="1 hour"),
        storage,
        clock=clock,
    )
    limiter = EmailSendLimiter(factory, factory, factory, SECRET, clock=clock)

    _ = await _sends(limiter, 1, purpose="enrollment", recipient="ada@example.com")

    keys = " ".join(storage.saved)
    assert len(storage.saved) == 3
    assert "ada" not in keys
    assert "example" not in keys


async def test_counting_with_no_secret_names_the_setting() -> None:
    clock = MockClock(NOW)
    factory = RateLimiterFactory(
        "sends",
        LimiterConfig("fixed_window", limit=5, interval="1 hour"),
        InMemoryStorage(clock),
        clock=clock,
    )
    limiter = EmailSendLimiter(factory, factory, factory, None, clock=clock)

    with pytest.raises(InvalidConfigurationError, match=re.escape('"email.secret"')):
        _ = await _sends(limiter, 1)


def test_its_reading_names_no_secret() -> None:
    assert repr(a_send_limiter(MockClock(NOW))) == "EmailSendLimiter()"
