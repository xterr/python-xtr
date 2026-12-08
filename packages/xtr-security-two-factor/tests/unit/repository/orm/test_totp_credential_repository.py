"""Authenticator-app enrolments in a database, a time step claimed by exactly one caller.

What every repository does is the contract suite's
(``tests/integration/test_repository_contract.py``); this is what only the
stored one does: it writes in a unit of work of its own, and commits.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.models import NOW, a_totp_credential
from tests.support.orm import CONNECTION, stored
from xtr_security_two_factor.model.totp_credential import TotpCredential
from xtr_security_two_factor.repository.orm.totp_credential_repository import (
    TotpCredentialRepository,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


async def test_a_save_commits_its_own_unit_and_nothing_of_the_one_under_way(
    tmp_path: Path,
) -> None:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        repository = TotpCredentialRepository(
            scope_factory,
            connection_registry,
            CONNECTION,
            TotpCredential,
        )

        async with scope_factory.unit_of_work():
            # Pending in the unit under way, which ends without committing it:
            # were the save made in that unit, its commit would store this too.
            under_way = await connection_registry.session(CONNECTION)
            under_way.add(a_totp_credential("pending", user_identifier="bob"))

            await repository.save(a_totp_credential(confirmed_at=NOW))

        assert await database.count("two_factor_totp_credential") == 1
        assert await repository.find("default", "ada") is not None
        assert await repository.find("default", "bob") is None


async def test_a_read_sees_nothing_the_unit_under_way_has_pending(tmp_path: Path) -> None:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        repository = TotpCredentialRepository(
            scope_factory,
            connection_registry,
            CONNECTION,
            TotpCredential,
        )

        async with scope_factory.unit_of_work():
            under_way = await connection_registry.session(CONNECTION)
            under_way.add(a_totp_credential("pending", user_identifier="bob"))

            assert await repository.find("default", "bob") is None
