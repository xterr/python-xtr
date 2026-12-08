"""Emailed codes in a database, each spent and counted by exactly one caller.

What every repository does is the contract suite's
(``tests/integration/test_email_repository_contract.py``); this is what only
the stored one does: it commits what it writes, in a unit of work of its own.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.models import LATER, NOW, an_email_auth_code
from tests.support.orm import CONNECTION, stored
from xtr_security_two_factor.model.email_auth_code import EmailAuthCode
from xtr_security_two_factor.repository.orm.email_auth_code_repository import (
    EmailAuthCodeRepository,
)

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.orm import Database

pytestmark = pytest.mark.anyio


async def _repository(database: Database) -> EmailAuthCodeRepository:
    scope_factory, connection_registry = await database.units()
    return EmailAuthCodeRepository(scope_factory, connection_registry, CONNECTION, EmailAuthCode)


async def test_a_code_spent_by_the_next_one_is_kept_as_a_row(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        repository = await _repository(database)

        await repository.issue(an_email_auth_code("first"))
        await repository.issue(an_email_auth_code("second", sent_at=NOW, expires_at=LATER))

        assert await database.count("two_factor_email_auth_code") == 2


async def test_the_sweep_commits_what_it_forgets(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        repository = await _repository(database)
        await repository.issue(an_email_auth_code())

        assert await repository.clear_expired(LATER) == 1
        assert await database.count("two_factor_email_auth_code") == 0
