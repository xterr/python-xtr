"""Backup codes in a database, each spent by exactly one caller.

What every repository does is the contract suite's
(``tests/integration/test_repository_contract.py``); this is what only the
stored one does: it commits what it writes, in a unit of work of its own.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.models import NOW, a_backup_code
from tests.support.orm import CONNECTION, stored
from xtr_security_two_factor.model.backup_code import BackupCode
from xtr_security_two_factor.repository.orm.backup_code_repository import BackupCodeRepository

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


async def test_the_codes_it_replaces_are_committed_one_row_each(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        repository = BackupCodeRepository(
            scope_factory, connection_registry, CONNECTION, BackupCode
        )

        await repository.replace_all("default", "ada", [a_backup_code("one"), a_backup_code("two")])

        assert await database.count("two_factor_backup_code") == 2


async def test_a_spent_code_is_kept_as_a_row(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        repository = BackupCodeRepository(
            scope_factory, connection_registry, CONNECTION, BackupCode
        )
        await repository.replace_all("default", "ada", [a_backup_code()])
        code = (await repository.find_unused("default", "ada"))[0]

        _ = await repository.spend(code, NOW)

        assert await database.count("two_factor_backup_code") == 1
