"""Trusted browsers kept in this process, each validator changed by exactly one caller.

What every repository does is the contract suite's
(``tests/integration/test_repository_contract.py``); this is what only the
in-process one does.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from xtr_clock import MockClock

from tests.support.models import NOW, a_trusted_device
from xtr_security_two_factor.repository.in_memory.trusted_device_repository import (
    TrustedDeviceRepository,
)

pytestmark = pytest.mark.anyio


async def test_it_hands_back_the_very_browser_it_was_given() -> None:
    repository = TrustedDeviceRepository(MockClock(NOW))
    device = a_trusted_device()

    await repository.save(device)

    assert await repository.find("device-1") is device


async def test_rotating_a_copy_rotates_the_held_browser_too() -> None:
    repository = TrustedDeviceRepository(MockClock(NOW))
    held = a_trusted_device(token_hash="hash-1")
    copy = a_trusted_device(token_hash="hash-1")
    await repository.save(held)

    assert await repository.rotate(copy, "hash-1", "hash-2", NOW) is True
    assert held.get_token_hash() == "hash-2"
    assert copy.get_token_hash() == "hash-2"


async def test_it_reads_the_end_of_a_trust_off_the_clock_it_was_given() -> None:
    clock = MockClock(NOW)
    repository = TrustedDeviceRepository(clock)
    await repository.save(a_trusted_device(expires_at=NOW + timedelta(minutes=1)))

    clock.sleep(120)

    assert await repository.clear_expired() == 1


async def test_without_a_clock_it_reads_the_systems() -> None:
    repository = TrustedDeviceRepository()
    await repository.save(a_trusted_device(expires_at=datetime(2000, 1, 1, tzinfo=UTC)))

    assert await repository.clear_expired() == 1


async def test_its_reading_names_how_many_browsers_it_holds_and_never_whose() -> None:
    repository = TrustedDeviceRepository(MockClock(NOW))
    await repository.save(a_trusted_device(user_identifier="grace"))

    assert repr(repository) == "TrustedDeviceRepository(held=1)"
