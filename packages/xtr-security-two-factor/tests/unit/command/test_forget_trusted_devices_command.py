"""``two-factor:trusted-devices:forget`` stops trusting one browser of a user, or all of them."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_console import CommandTester, ExitCode

from tests.support.console import console_kernel, running
from tests.support.models import a_trusted_device
from xtr_security_two_factor import TrustedDeviceRepositoryInterface

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

pytestmark = pytest.mark.anyio

_COMMAND: Final = "two-factor:trusted-devices:forget"


@pytest.fixture
async def console() -> AsyncIterator[tuple[CommandTester, TrustedDeviceRepositoryInterface]]:
    """Store two browsers of ada and one of eve, then hand over the command and the store."""
    async with running(console_kernel()) as (application, container):
        devices = await container.get(TrustedDeviceRepositoryInterface)
        await devices.save(a_trusted_device("browser-1"))
        await devices.save(a_trusted_device("browser-2"))
        await devices.save(a_trusted_device("eve-browser", user_identifier="eve"))
        yield CommandTester(application, _COMMAND, width=200), devices


async def _identifiers(devices: TrustedDeviceRepositoryInterface, user: str) -> set[str]:
    return {device.get_identifier() for device in await devices.list("default", user)}


async def test_the_browser_named_is_forgotten(
    console: tuple[CommandTester, TrustedDeviceRepositoryInterface],
) -> None:
    tester, devices = console

    code = await tester.execute(["ada", "browser-1"])

    assert code == ExitCode.SUCCESS
    assert 'The browser "browser-1" "ada" in the realm "default" trusted is forgotten.' in (
        tester.display
    )
    assert await _identifiers(devices, "ada") == {"browser-2"}


async def test_every_browser_of_the_user_is_forgotten_with_all(
    console: tuple[CommandTester, TrustedDeviceRepositoryInterface],
) -> None:
    tester, devices = console

    code = await tester.execute(["ada", "--all"])

    assert code == ExitCode.SUCCESS
    assert await _identifiers(devices, "ada") == set()
    assert await _identifiers(devices, "eve") == {"eve-browser"}


async def test_a_browser_of_someone_else_is_never_forgotten(
    console: tuple[CommandTester, TrustedDeviceRepositoryInterface],
) -> None:
    tester, devices = console

    code = await tester.execute(["ada", "eve-browser"])

    assert code == ExitCode.FAILURE
    assert 'trusted no browser identified as "eve-browser"' in tester.display
    assert await _identifiers(devices, "eve") == {"eve-browser"}


async def test_an_unknown_browser_is_reported(
    console: tuple[CommandTester, TrustedDeviceRepositoryInterface],
) -> None:
    tester, _ = console

    code = await tester.execute(["ada", "no-such-browser"])

    assert code == ExitCode.FAILURE


@pytest.mark.parametrize(
    "arguments", [["ada"], ["ada", "browser-1", "--all"]], ids=["none", "both"]
)
async def test_naming_neither_or_both_is_refused(
    console: tuple[CommandTester, TrustedDeviceRepositoryInterface],
    arguments: list[str],
) -> None:
    tester, devices = console

    code = await tester.execute(arguments)

    assert code == ExitCode.INVALID
    assert "Name the browser to forget, or pass --all" in tester.display
    assert await _identifiers(devices, "ada") == {"browser-1", "browser-2"}
