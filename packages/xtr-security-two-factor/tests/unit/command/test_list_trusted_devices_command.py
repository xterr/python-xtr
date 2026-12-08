"""``two-factor:trusted-devices:list`` shows the browsers a user trusted."""

from __future__ import annotations

from typing import Final

import pytest
from xtr_console import CommandTester, ExitCode

from tests.support.console import console_kernel, running
from tests.support.models import NOW, a_trusted_device
from xtr_security_two_factor import TrustedDeviceRepositoryInterface

pytestmark = pytest.mark.anyio

_COMMAND: Final = "two-factor:trusted-devices:list"


async def test_each_browser_of_the_user_is_listed_with_its_label_and_moments() -> None:
    async with running(console_kernel()) as (application, container):
        devices = await container.get(TrustedDeviceRepositoryInterface)
        await devices.save(a_trusted_device("browser-1", label="Firefox on macOS"))
        await devices.save(a_trusted_device("browser-2"))
        await devices.save(a_trusted_device("eve-browser", user_identifier="eve"))
        tester = CommandTester(application, _COMMAND, width=200)

        code = await tester.execute(["ada"])

    assert code == ExitCode.SUCCESS
    assert "browser-1" in tester.display
    assert "Firefox on macOS" in tester.display
    assert "browser-2" in tester.display
    assert "unknown" in tester.display
    assert NOW.isoformat(timespec="seconds") in tester.display
    assert "never" in tester.display
    assert "eve-browser" not in tester.display


async def test_a_user_who_trusted_nothing_is_told_so() -> None:
    async with running(console_kernel()) as (application, _container):
        tester = CommandTester(application, _COMMAND, width=200)

        code = await tester.execute(["ada", "--realm", "staff"])

    assert code == ExitCode.SUCCESS
    assert '"ada" trusted no browser in the realm "staff".' in tester.display
