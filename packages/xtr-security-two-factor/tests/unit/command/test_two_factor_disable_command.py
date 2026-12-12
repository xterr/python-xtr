"""``two-factor:disable`` forgets every second factor a user holds."""

from __future__ import annotations

from typing import Final

import pytest
from xtr_console import CommandTester, ExitCode

from tests.fixtures.console_app.listeners import FACTOR_CHANGES
from tests.support.console import console_kernel, running
from tests.support.models import (
    NOW,
    a_backup_code,
    a_totp_credential,
    a_trusted_device,
    an_email_auth_code,
    an_email_credential,
)
from xtr_security_two_factor import (
    BackupCodeRepositoryInterface,
    EmailAuthCodeRepositoryInterface,
    EmailCredentialRepositoryInterface,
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


async def test_the_users_addresses_and_the_codes_sent_to_them_are_forgotten() -> None:
    async with running(console_kernel()) as (application, container):
        addresses = await container.get(EmailCredentialRepositoryInterface)
        codes = await container.get(EmailAuthCodeRepositoryInterface)
        await addresses.save(an_email_credential("working", confirmed_at=NOW))
        await addresses.save(an_email_credential("new", recipient="new@example.com"))
        await addresses.save(an_email_credential("eve's", user_identifier="eve", confirmed_at=NOW))
        await codes.issue(an_email_auth_code())
        tester = CommandTester(application, _COMMAND, width=200)

        _ = await tester.execute(["ada"])

        assert await addresses.find("default", "ada") is None
        assert await addresses.find_pending("default", "ada") is None
        assert await codes.find_last("default", "ada", "sign_in") is None
        assert await addresses.find("default", "eve") is not None


async def test_only_the_realm_named_is_forgotten() -> None:
    async with running(console_kernel()) as (application, container):
        credentials = await container.get(TotpCredentialRepositoryInterface)
        await credentials.save(a_totp_credential(confirmed_at=NOW))
        await credentials.save(a_totp_credential("staff-app", realm="staff", confirmed_at=NOW))
        tester = CommandTester(application, _COMMAND, width=200)

        _ = await tester.execute(["ada", "--realm", "staff"])

        assert await credentials.find("staff", "ada") is None
        assert await credentials.find("default", "ada") is not None


async def test_each_kind_forgotten_is_announced() -> None:
    FACTOR_CHANGES.events.clear()
    async with running(console_kernel()) as (application, container):
        credentials = await container.get(TotpCredentialRepositoryInterface)
        addresses = await container.get(EmailCredentialRepositoryInterface)
        await credentials.save(a_totp_credential(confirmed_at=NOW))
        await addresses.save(an_email_credential(confirmed_at=NOW))
        tester = CommandTester(application, _COMMAND, width=200)

        _ = await tester.execute(["ada"])

    assert FACTOR_CHANGES.factor_changes() == [
        ("ada", "default", "totp", "removed", None),
        ("ada", "default", "email", "removed", "ada@example.com"),
    ]


async def test_a_user_holding_nothing_is_announced_nothing() -> None:
    FACTOR_CHANGES.events.clear()
    async with running(console_kernel()) as (application, _):
        tester = CommandTester(application, _COMMAND, width=200)

        code = await tester.execute(["ada"])

    assert code == ExitCode.SUCCESS
    assert FACTOR_CHANGES.events == []
