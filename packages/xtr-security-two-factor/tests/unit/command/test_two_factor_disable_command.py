"""``two-factor:disable`` forgets every second factor a user holds."""

from __future__ import annotations

from typing import Final

import pytest
from xtr_console import CommandTester, ExitCode

from tests.support.console import console_kernel, running
from tests.support.models import NOW, a_backup_code, a_totp_credential, a_trusted_device
from xtr_security_two_factor import (
    BackupCodeRepositoryInterface,
    TotpCredentialRepositoryInterface,
    TrustedDeviceRepositoryInterface,
)

pytestmark = pytest.mark.anyio

_COMMAND: Final = "two-factor:disable"


async def test_every_factor_of_the_user_is_forgotten_and_no_one_elses() -> None:
    async with running(console_kernel()) as (application, container):
        credentials = await container.get(TotpCredentialRepositoryInterface)
        codes = await container.get(BackupCodeRepositoryInterface)
        devices = await container.get(TrustedDeviceRepositoryInterface)
        await credentials.save(a_totp_credential().confirm(NOW))
        await credentials.save(a_totp_credential("ada-new-app"))
        await credentials.save(
            a_totp_credential("eve-app", user_identifier="eve", confirmed_at=NOW)
        )
        await codes.replace_all("default", "ada", [a_backup_code()])
        await devices.save(a_trusted_device())
        tester = CommandTester(application, _COMMAND, width=200)

        code = await tester.execute(["ada"])

        assert code == ExitCode.SUCCESS
        assert 'Every second factor of "ada" in the realm "default" is forgotten.' in (
            tester.display
        )
        assert await credentials.find("default", "ada") is None
        assert await credentials.find_pending("default", "ada") is None
        assert await codes.find_unused("default", "ada") == ()
        assert await devices.list("default", "ada") == ()
        assert await credentials.find("default", "eve") is not None


async def test_only_the_realm_named_is_forgotten() -> None:
    async with running(console_kernel()) as (application, container):
        credentials = await container.get(TotpCredentialRepositoryInterface)
        await credentials.save(a_totp_credential(confirmed_at=NOW))
        await credentials.save(a_totp_credential("staff-app", realm="staff", confirmed_at=NOW))
        tester = CommandTester(application, _COMMAND, width=200)

        _ = await tester.execute(["ada", "--realm", "staff"])

        assert await credentials.find("staff", "ada") is None
        assert await credentials.find("default", "ada") is not None
