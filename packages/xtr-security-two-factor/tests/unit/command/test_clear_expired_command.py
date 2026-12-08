"""``two-factor:clear-expired`` sweeps the trusted browsers whose trust has ended."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

import pytest
from xtr_console import CommandTester, ExitCode

from tests.support.console import console_kernel, running
from tests.support.models import a_trusted_device
from xtr_security_two_factor import TrustedDeviceRepositoryInterface

pytestmark = pytest.mark.anyio

_COMMAND: Final = "two-factor:clear-expired"

#: Long past, so a trust ending then has certainly ended.
_SPENT: Final = datetime(2020, 1, 2, 3, 4, 5, tzinfo=UTC)

#: Long ahead, so a trust ending then certainly has not.
_LIVE: Final = datetime(2099, 1, 2, 3, 4, 5, tzinfo=UTC)


async def test_the_ended_trusts_are_swept_and_the_rest_kept() -> None:
    async with running(console_kernel()) as (application, container):
        devices = await container.get(TrustedDeviceRepositoryInterface)
        await devices.save(a_trusted_device("ended", expires_at=_SPENT))
        await devices.save(a_trusted_device("live", expires_at=_LIVE))
        tester = CommandTester(application, _COMMAND, width=200)

        code = await tester.execute()

        assert code == ExitCode.SUCCESS
        assert "Cleared 1 expired trusted browser." in tester.display
        assert await devices.find("ended") is None
        assert await devices.find("live") is not None


async def test_nothing_ended_is_reported_in_the_plural() -> None:
    async with running(console_kernel()) as (application, _container):
        tester = CommandTester(application, _COMMAND, width=200)

        _ = await tester.execute()

    assert "Cleared 0 expired trusted browsers." in tester.display
