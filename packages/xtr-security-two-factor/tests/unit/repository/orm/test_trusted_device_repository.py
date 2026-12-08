"""Trusted browsers in a database, each validator changed by exactly one caller.

What every repository does is the contract suite's
(``tests/integration/test_repository_contract.py``); this is what only the
stored one does: it reads the end of a trust off its clock, and commits.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

import pytest
from xtr_clock import MockClock

from tests.support.models import NOW, a_trusted_device
from tests.support.orm import CONNECTION, stored
from xtr_security_two_factor.model.trusted_device import TrustedDevice
from xtr_security_two_factor.repository.orm.trusted_device_repository import (
    TrustedDeviceRepository,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


async def test_it_reads_the_end_of_a_trust_off_the_clock_it_was_given(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        clock = MockClock(NOW)
        repository = TrustedDeviceRepository(
            scope_factory,
            connection_registry,
            CONNECTION,
            TrustedDevice,
            clock,
        )
        await repository.save(a_trusted_device(expires_at=NOW + timedelta(minutes=1)))

        clock.sleep(120)

        assert await repository.clear_expired() == 1
        assert await database.count("two_factor_trusted_device") == 0


async def test_without_a_clock_it_reads_the_systems(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        repository = TrustedDeviceRepository(
            scope_factory,
            connection_registry,
            CONNECTION,
            TrustedDevice,
        )
        await repository.save(a_trusted_device(expires_at=datetime(2000, 1, 1, tzinfo=UTC)))

        assert await repository.clear_expired() == 1
