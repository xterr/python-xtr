"""Counting the codes sent by email, and telling how long to wait once too many were."""

from __future__ import annotations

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


async def _sends(
    limiter: EmailSendLimiter,
    count: int,
    *,
    purpose: str = "sign_in",
    user_identifier: str = "ada",
    recipient: str = "ada@example.com",
    realm: str = "default",
) -> list[int]:
    return [
        await limiter.consume(
            realm=realm,
            user_identifier=user_identifier,
            purpose=purpose,
            recipient=recipient,
        )
        for _ in range(count)
    ]


async def test_the_codes_within_the_limit_are_counted() -> None:
    assert await _sends(a_send_limiter(MockClock(NOW)), 5) == [0] * 5


async def test_one_past_the_limit_is_told_the_seconds_to_wait() -> None:
    limiter = a_send_limiter(MockClock(NOW))
    _ = await _sends(limiter, 5)

    waited = await _sends(limiter, 1)

    assert 0 < waited[0] <= 3600


async def test_the_limit_is_counted_per_purpose_user_and_realm() -> None:
    limiter = a_send_limiter(MockClock(NOW), send_limit=1)
    _ = await _sends(limiter, 1)

    assert await _sends(limiter, 1, purpose="enrollment", recipient="new@example.com") == [0]
    assert await _sends(limiter, 1, user_identifier="bob") == [0]
    assert await _sends(limiter, 1, realm="admin") == [0]


async def test_an_hour_later_a_code_is_counted_again() -> None:
    clock = MockClock(NOW)
    limiter = a_send_limiter(clock)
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
    limiter = a_send_limiter(MockClock(NOW), recipient_send_limit=1)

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


async def test_the_counting_keys_name_neither_the_user_nor_the_address() -> None:
    storage = _RecordingStorage()
    factory = RateLimiterFactory(
        "sends",
        LimiterConfig("fixed_window", limit=5, interval="1 hour"),
        storage,
    )
    limiter = EmailSendLimiter(factory, factory, SECRET, clock=MockClock(NOW))

    _ = await _sends(limiter, 1, purpose="enrollment", recipient="ada@example.com")

    keys = " ".join(storage.saved)
    assert len(storage.saved) == 2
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
    limiter = EmailSendLimiter(factory, factory, None, clock=clock)

    with pytest.raises(InvalidConfigurationError, match=re.escape('"email.secret"')):
        _ = await _sends(limiter, 1)


def test_its_reading_names_no_secret() -> None:
    assert repr(a_send_limiter(MockClock(NOW))) == "EmailSendLimiter()"
