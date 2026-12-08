"""Backup codes kept in this process, each spent by exactly one caller.

What every repository does is the contract suite's
(``tests/integration/test_repository_contract.py``); this is what only the
in-process one does.
"""

from __future__ import annotations

import pytest

from tests.support.models import NOW, a_backup_code
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository,
)

pytestmark = pytest.mark.anyio


async def test_it_hands_back_the_very_codes_it_was_given() -> None:
    repository = BackupCodeRepository()
    code = a_backup_code()

    await repository.replace_all("default", "ada", [code])

    assert await repository.find_unused("default", "ada") == (code,)


async def test_spending_the_held_code_marks_it_once() -> None:
    repository = BackupCodeRepository()
    code = a_backup_code()
    await repository.replace_all("default", "ada", [code])

    assert await repository.spend(code, NOW) is True
    assert code.get_used_at() == NOW


async def test_spending_a_copy_marks_the_held_code_too() -> None:
    repository = BackupCodeRepository()
    held = a_backup_code()
    copy = a_backup_code()
    await repository.replace_all("default", "ada", [held])

    assert await repository.spend(copy, NOW) is True
    assert held.get_used_at() == NOW
    assert copy.get_used_at() == NOW


async def test_its_reading_names_how_many_users_codes_it_holds_and_never_whose() -> None:
    repository = BackupCodeRepository()
    await repository.replace_all("default", "grace", [a_backup_code(user_identifier="grace")])

    assert repr(repository) == "BackupCodeRepository(held=1)"
