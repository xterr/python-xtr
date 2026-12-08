"""Email addresses in a database, a begun one confirmed by exactly one caller.

What every repository does is the contract suite's
(``tests/integration/test_email_repository_contract.py``); this is what only
the stored one does: it commits what it writes, in a unit of work of its own.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.models import EARLIER, NOW, an_email_credential
from tests.support.orm import CONNECTION, stored
from xtr_security_two_factor.model.email_credential import EmailCredential
from xtr_security_two_factor.repository.orm.email_credential_repository import (
    EmailCredentialRepository,
)

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.orm import Database

pytestmark = pytest.mark.anyio


async def _repository(database: Database) -> EmailCredentialRepository:
    scope_factory, connection_registry = await database.units()
    return EmailCredentialRepository(
        scope_factory,
        connection_registry,
        CONNECTION,
        EmailCredential,
    )


async def test_a_save_commits_its_own_unit(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        repository = await _repository(database)

        await repository.save(an_email_credential())

        assert await database.count("two_factor_email_credential") == 1


async def test_a_confirmation_leaves_one_row_for_the_user(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        repository = await _repository(database)
        await repository.save(an_email_credential("working", confirmed_at=EARLIER))
        await repository.save(an_email_credential("new"))
        pending = await repository.find_pending("default", "ada")
        assert pending is not None

        _ = await repository.confirm(pending, NOW)

        assert await database.count("two_factor_email_credential") == 1


async def test_a_confirmation_that_loses_changes_no_row(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        repository = await _repository(database)
        await repository.save(an_email_credential("working", confirmed_at=EARLIER))

        assert await repository.confirm(an_email_credential("never-begun"), NOW) is False
        found = await repository.find("default", "ada")

        assert await database.count("two_factor_email_credential") == 1
        assert found is not None
        assert found.get_identifier() == "working"
