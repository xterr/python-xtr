"""``two-factor:status`` shows the second factors a user holds."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_console import CommandTester, ExitCode

from tests.fixtures.console_app.config import APP_ONLY_ENV
from tests.support.console import console_kernel, running
from tests.support.models import (
    EARLIER,
    NOW,
    a_backup_code,
    a_totp_credential,
    a_trusted_device,
    an_email_credential,
)
from xtr_security_two_factor import (
    BackupCodeRepositoryInterface,
    EmailCredentialRepositoryInterface,
    TotpCredentialRepositoryInterface,
    TrustedDeviceRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from xtr_service_contracts import ContainerInterface

pytestmark = pytest.mark.anyio

_COMMAND: Final = "two-factor:status"


@pytest.fixture
async def console() -> AsyncIterator[tuple[CommandTester, ContainerInterface]]:
    async with running(console_kernel()) as (application, container):
        yield CommandTester(application, _COMMAND, width=200), container


def _state_of(display: str, factor: str) -> str | None:
    """Return what the table shows for ``factor``, or ``None`` when it has no row."""
    for line in display.splitlines():
        cells = [cell.strip() for cell in line.split("│")]
        if len(cells) > 2 and cells[1] == factor:
            return cells[2]
    return None


async def test_a_user_holding_nothing_is_shown_none_of_each(
    console: tuple[CommandTester, ContainerInterface],
) -> None:
    tester, _ = console

    code = await tester.execute(["ada"])

    assert code == ExitCode.SUCCESS
    assert 'Second factors of "ada" in the realm "default"' in tester.display
    assert _state_of(tester.display, "Authenticator app") == "none"
    assert _state_of(tester.display, "Email address") == "none"
    assert _state_of(tester.display, "Backup codes left") == "0"
    assert _state_of(tester.display, "Trusted browsers") == "0"


async def test_every_factor_a_user_holds_is_shown(
    console: tuple[CommandTester, ContainerInterface],
) -> None:
    tester, container = console
    credentials = await container.get(TotpCredentialRepositoryInterface)
    await credentials.save(a_totp_credential().confirm(NOW))
    codes = await container.get(BackupCodeRepositoryInterface)
    await codes.replace_all("default", "ada", [a_backup_code("one"), a_backup_code("two")])
    devices = await container.get(TrustedDeviceRepositoryInterface)
    await devices.save(a_trusted_device())

    code = await tester.execute(["ada"])

    assert code == ExitCode.SUCCESS
    assert _state_of(tester.display, "Authenticator app") == f"confirmed {NOW.isoformat()}"
    assert _state_of(tester.display, "Backup codes left") == "2"
    assert _state_of(tester.display, "Trusted browsers") == "1"


async def test_an_address_is_shown_by_its_standing_and_masked_as_the_code_page_shows_it(
    console: tuple[CommandTester, ContainerInterface],
) -> None:
    tester, container = console
    addresses = await container.get(EmailCredentialRepositoryInterface)
    await addresses.save(an_email_credential("working", confirmed_at=EARLIER))
    await addresses.save(an_email_credential("new", recipient="new@example.org"))

    _ = await tester.execute(["ada"])

    assert _state_of(tester.display, "Email address") == (
        f"confirmed {EARLIER.isoformat()} (a***@e***.com); "
        f"another begun {NOW.isoformat()} (n***@e***.org), not confirmed yet"
    )
    assert "ada@example.com" not in tester.display
    assert "new@example.org" not in tester.display


async def test_an_address_never_confirmed_is_shown_as_begun_and_masked(
    console: tuple[CommandTester, ContainerInterface],
) -> None:
    tester, container = console
    addresses = await container.get(EmailCredentialRepositoryInterface)
    await addresses.save(an_email_credential(recipient="ada@example.com"))

    _ = await tester.execute(["ada"])

    assert _state_of(tester.display, "Email address") == (
        f"begun {NOW.isoformat()} (a***@e***.com), never confirmed"
    )


async def test_an_app_never_confirmed_is_shown_as_begun(
    console: tuple[CommandTester, ContainerInterface],
) -> None:
    tester, container = console
    credentials = await container.get(TotpCredentialRepositoryInterface)
    await credentials.save(a_totp_credential())

    _ = await tester.execute(["ada"])

    assert _state_of(tester.display, "Authenticator app") == (
        f"begun {NOW.isoformat()}, never confirmed"
    )


async def test_another_app_begun_beside_the_confirmed_one_is_shown_too(
    console: tuple[CommandTester, ContainerInterface],
) -> None:
    tester, container = console
    credentials = await container.get(TotpCredentialRepositoryInterface)
    await credentials.save(a_totp_credential("working", confirmed_at=NOW))
    await credentials.save(a_totp_credential("new"))

    _ = await tester.execute(["ada"])

    assert _state_of(tester.display, "Authenticator app") == (
        f"confirmed {NOW.isoformat()}; another begun {NOW.isoformat()}, not confirmed yet"
    )


async def test_the_realm_is_the_one_named(
    console: tuple[CommandTester, ContainerInterface],
) -> None:
    tester, container = console
    credentials = await container.get(TotpCredentialRepositoryInterface)
    await credentials.save(a_totp_credential(realm="staff").confirm(NOW))

    _ = await tester.execute(["ada", "--realm", "staff"])

    assert 'in the realm "staff"' in tester.display
    assert _state_of(tester.display, "Authenticator app") == f"confirmed {NOW.isoformat()}"


async def test_a_factor_not_offered_is_not_shown() -> None:
    async with running(console_kernel(APP_ONLY_ENV)) as (application, _container):
        tester = CommandTester(application, _COMMAND, width=200)

        code = await tester.execute(["ada"])

    assert code == ExitCode.SUCCESS
    assert _state_of(tester.display, "Authenticator app") == "none"
    assert _state_of(tester.display, "Backup codes left") is None
    assert _state_of(tester.display, "Trusted browsers") is None
    assert _state_of(tester.display, "Email address") is None
