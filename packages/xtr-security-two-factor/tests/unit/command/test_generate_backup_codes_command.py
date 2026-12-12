"""``two-factor:backup-codes:generate`` issues a user a new set of backup codes."""

from __future__ import annotations

import re
from typing import Final, cast

import pytest
from xtr_console import CommandTester, ExitCode

from tests.fixtures.console_app.listeners import FACTOR_CHANGES
from tests.support.console import console_kernel, running
from xtr_security_two_factor import BackupCodeRepositoryInterface

pytestmark = pytest.mark.anyio

_COMMAND: Final = "two-factor:backup-codes:generate"

#: How a code is shown: four groups of four base32 characters.
_SHOWN: Final = re.compile(r"[A-Z2-7]{4}-[A-Z2-7]{4}-[A-Z2-7]{4}-[A-Z2-7]{4}")


async def test_the_codes_are_printed_once_and_kept_as_hashes() -> None:
    async with running(console_kernel()) as (application, container):
        tester = CommandTester(application, _COMMAND, width=200)

        code = await tester.execute(["ada"])

        printed = cast("list[str]", _SHOWN.findall(tester.display))
        codes = await container.get(BackupCodeRepositoryInterface)
        stored = await codes.find_unused("default", "ada")

    assert code == ExitCode.SUCCESS
    assert '3 backup codes issued to "ada" in the realm "default"' in tester.display
    assert len(set(printed)) == 3
    assert len(stored) == 3
    assert all(shown not in stored[0].get_code_hash() for shown in printed)


async def test_the_codes_are_issued_in_the_realm_named() -> None:
    async with running(console_kernel()) as (application, container):
        tester = CommandTester(application, _COMMAND, width=200)

        _ = await tester.execute(["ada", "--realm", "staff"])

        codes = await container.get(BackupCodeRepositoryInterface)
        staff = await codes.find_unused("staff", "ada")
        default = await codes.find_unused("default", "ada")

    assert (len(staff), len(default)) == (3, 0)


async def test_the_codes_issued_are_announced() -> None:
    FACTOR_CHANGES.events.clear()
    async with running(console_kernel()) as (application, _):
        tester = CommandTester(application, _COMMAND, width=200)

        _ = await tester.execute(["ada", "--realm", "staff"])

    assert FACTOR_CHANGES.factor_changes() == [
        ("ada", "staff", "backup_codes", "enrolled", None),
    ]
